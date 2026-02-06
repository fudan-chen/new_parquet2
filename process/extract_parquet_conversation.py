#!/usr/bin/env python3
import hashlib
import pandas as pd
import json
import io
import os
import sys
import base64
import traceback
from pathlib import Path
from io import BytesIO
from PIL import Image
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from transform import transform_single_line_conversation, DATA_SCHEMA_CONFIG
from utils import get_image_bytes, save_image_auto_format, ensure_dir


# ---------------------------------------------
# 单个处理逻辑
# ---------------------------------------------
def process_single_parquet_conversation(parquet_file: str, output_dir: str, root_dir: str, 
                                        has_language: bool = False,
                                        cols_config: dict = None):
    """
    处理单个 Parquet 文件，提取图像和文本数据
    Args:
        parquet_file: parquet 文件的绝对路径
        output_dir:  输出结果的根目录
        root_dir:    输入数据的根目录，用于计算相对路径结构
        has_language: 是否有语言层级（True=有语言目录，False=无语言目录）
        cols_config: 字段映射字典, e.g., {'image': 'image', 'conversation': 'conversation', 'id': 'id'}
    """
    if cols_config is None:
        cols_config = {'image': 'image', 'conversation': 'conversation', 'id': 'id'}

    image_key = cols_config.get('image', 'image')
    conversation_key = cols_config.get('conversation', 'conversation')
    id_key = cols_config.get('id', 'id')

    # 1. 计算层级信息
    parquet_path = Path(parquet_file)
    root = Path(root_dir)
    output = Path(output_dir)
    
    # 计算相对路径
    # 无语言: AI2D_GPT4V/train-00000.parquet
    # 有语言: EN/part00_0/train-00000.parquet
    rel_path = parquet_path.relative_to(root)
    
    # 提取路径部分
    parts = list(rel_path.parts)
    subdirs = parts[:-1]  # 所有目录层级
    filename = parts[-1]   # parquet 文件名
    
    # 获取 category (root_dir 的名字)
    category = root.name  # 'STEM'
    
    # 2. 根据 has_language 参数处理路径
    if has_language and len(subdirs) > 0:
        # 有语言层级：第一层是语言目录
        language = subdirs[0]  # 'EN' 或 'CN'
        remaining_subdirs = subdirs[1:]  # 语言之后的子目录
        
        # 图片ID前缀：category + 所有subdirs（包括语言）
        # 例如: sa1b__EN__part00_0
        prefix_parts = [category] + subdirs
        image_id_prefix = "__".join(prefix_parts)
        
        # 输出路径：.../processed/category/language/images
        final_image_dir = output / category / language / "images"
        final_jsonl_dir = output / category / language / "jsonl"
        
        # JSONL文件名：使用语言之后的子目录
        jsonl_subdirs = remaining_subdirs
    else:
        # 无语言层级
        language = None
        
        # 图片ID前缀：category + 所有subdirs
        # 例如: STEM__AI2D_GPT4V
        prefix_parts = [category] + subdirs
        image_id_prefix = "__".join(prefix_parts)
        
        # 输出路径：.../processed/category/images
        final_image_dir = output / category / "images"
        final_jsonl_dir = output / category / "jsonl"
        
        # JSONL文件名：使用所有子目录
        jsonl_subdirs = subdirs

    ensure_dir(final_image_dir)
    ensure_dir(final_jsonl_dir)

    # 定义当前 Parquet 对应的单个 JSONL (之后可以手动或脚本合并这些 jsonl)
    jsonl_prefix = "__".join(jsonl_subdirs) if jsonl_subdirs else "root"
    jsonl_file = final_jsonl_dir / f"{jsonl_prefix}__{Path(filename).stem}.jsonl"
    
    print(f'Processing: {parquet_file}')
    if has_language and len(subdirs) > 0:
        print(f'  Category: {category}, Language: {language}')
    else:
        print(f'  Category: {category}')
    print(f'  -> JSONL: {jsonl_file}')
    print(f'  -> Images: {final_image_dir}')

    total_rows = 0
    js_list = []
    
    try:
        df = pd.read_parquet(parquet_file) 
        total_rows = df.shape[0]

        kept, total, errors = 0, 0, 0
        
        for _, row in df.iterrows():
            total += 1

            # 具体根据parquet数据集结构调整,这个是bee相关
            img_data     = row[image_key]               # Dynamic key
            conversation = row[cols_config['text']]     # Dynamic key
            sample_id    = row[id_key]                  # Dynamic key
            source        = row.get('source', '')
            image_wh      = row.get('img_size', None)
            
            # 构建完整的图片ID: {image_id_prefix}__{original_id}
            # 无语言: STEM__AI2D_GPT4V__ai2d_azuregpt_1006
            # 有语言: sa1b__EN__part00_0__1234
            image_id = f"{image_id_prefix}__{sample_id}"

            try:
                img_bytes = get_image_bytes(img_data)

                # 调用保存图片（会自动添加正确的后缀）
                image_path, filename_with_ext, w, h = save_image_auto_format(image_id, img_bytes, final_image_dir)
                
                # 对 ID 进行处理，可以方便知道是哪一个 Parquet 文件的数据
                # STEM__AI2D_GPT4V__ai2d_azuregpt_1006__train-00000-of-00010
                sample_id_with_parquet = f"{Path(filename_with_ext).stem}__{parquet_path.stem}_total_{total_rows:05d}_kept_{total:05d}"

                if image_path:
                    image_meta = {"url": filename_with_ext, "image_wh": [w, h]}
                    
                    transformed_conversation = transform_single_line_conversation(
                        conversation, sample_id_with_parquet, image_meta, DATA_SCHEMA_CONFIG
                    )
                    if source:
                        transformed_conversation['source'] = source
                    js_list.append(transformed_conversation)
                    kept += 1
                    
            except Exception as e:
                errors += 1
                print(f"Failed to process image {sample_id_with_parquet} ERROR: {e}")
                
        # 写入JSONL文件
        with open(jsonl_file, "w", encoding="utf-8") as f:
            for item in js_list:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")

        print(f'  ✓ Processed {kept}/{total_rows} samples ({errors} errors)')

    except Exception as e:
        print(f'Error processing {parquet_file}: {traceback.format_exc()}')
        raise e
    
    parquet_file_str = str(parquet_file) if hasattr(parquet_file, '__str__') else parquet_file
    
    return {
        'parquet_file': parquet_file_str,
        'input_rows': total_rows,
        'process_samples': len(js_list),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract conversations and images from Parquet files.")
    parser.add_argument("--parquet_file", type=str, required=True, help="Path to the single parquet file to process.")
    parser.add_argument("--output_dir", type=str, required=True, help="Directory to save the processed output.")
    parser.add_argument("--root_dir", type=str, required=True, help="Root directory of the dataset (used to determine relative paths).")
    parser.add_argument("--has_language", action="store_true", help="Whether the dataset has a language subdirectory layer (e.g., EN/CN).")
    parser.add_argument("--image_key", type=str, default="image", help="Column name for image binary data.")
    parser.add_argument("--conversation_key", type=str, default="conversations", help="Column name for text/conversation.")
    parser.add_argument("--id_key", type=str, default="id", help="Column name for sample ID.")

    args = parser.parse_args()

    config = {
        'image': args.image_key, 
        'conversation': args.conversation_key, 
        'id': args.id_key
    }

    process_single_parquet_conversation(
        args.parquet_file, args.output_dir, args.root_dir, 
        args.has_language, 
        cols_config=config
    )
"""
使用示例:

1. 对话数据（无语言分类）:
python extract_parquet_conversation.py \
  --parquet_file /path/main/STEM/AI2D_GPT4V/train-00000.parquet \
  --root_dir /path/main/STEM \
  --output_dir /path/processed

结果:
  - 图片: /path/processed/STEM/images/STEM__AI2D_GPT4V__ai2d_azuregpt_1006.jpg
  - JSONL: /path/processed/STEM/jsonl/AI2D_GPT4V__train-00000.jsonl

2. Caption数据（有语言分类）:
python extract_parquet_conversation.py \
  --parquet_file /path/main/sa1b/EN/part00_0/train-00000.parquet \
  --root_dir /path/main/sa1b \
  --output_dir /path/processed \
  --has_language

结果:
  - 图片: /path/processed/sa1b/EN/images/sa1b__EN__part00_0__1234.png
  - JSONL: /path/processed/sa1b/EN/jsonl/part00_0__train-00000.jsonl
"""