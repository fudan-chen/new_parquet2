import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from process import process_single_parquet_pretrain, process_single_parquet_conversation

def process_dataset_recursively(input_path: str, output_dir: str, has_language: bool = False,
                                process_fun=process_single_parquet_conversation, max_workers: int = 4, cols_config=dict):
    """
    遍历 input_path 下的所有 parquet 文件并处理 (支持单文件或目录)
    """
    input_p = Path(input_path)
    
    # 1. 如果输入是单个文件
    if input_p.is_file():
        if input_p.suffix == '.parquet':
            print(f"Processing single file: {input_p}")
            process_fun(str(input_p), output_dir, input_path, has_language)
        else:
            print(f"Skipping non-parquet file: {input_p}")
        return

    # 2. 如果输入是目录，查找所有 parquet 文件
    parquet_files = sorted(list(input_p.rglob("*.parquet")))
    total_files = len(parquet_files)
    print(f"Found {total_files} parquet files in {input_path}")
    
    if total_files == 0:
        return

    # 3. 多线程并行处理
    print(f"Starting processing with {max_workers} workers...")
    
    success_count = 0
    fail_count = 0

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # 提交所有任务
        future_to_file = {
            executor.submit(process_fun, str(p), output_dir, input_path, has_language, cols_config): p 
            for p in parquet_files
        }
        
        # 获取结果
        for i, future in enumerate(as_completed(future_to_file)):
            p = future_to_file[future]
            try:
                res = future.result()
                # 简单的进度打印
                print(f"[{i+1}/{total_files}] Finished: {p.name} (Samples: {res.get('process_samples', 0)})")
                success_count += 1
            except Exception as exc:
                print(f"[{i+1}/{total_files}] Failed: {p.name} generated an exception: {exc}")
                fail_count += 1

    print(f"\nAll tasks completed. Success: {success_count}, Failed: {fail_count}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract (captions or conversation) and images from Parquet files.")
    parser.add_argument("--input_path", type=str, required=True, help="Path to the parquet file or directory to process.")
    parser.add_argument("--output_dir", type=str, required=True, help="Directory to save the processed output.")
    def str2bool(v):
        if isinstance(v, bool):
            return v
        if v.lower() in ('yes', 'true', 't', 'y', '1'):
            return True
        elif v.lower() in ('no', 'false', 'f', 'n', '0'):
            return False
        else:
            return False # 默认 False
    # parser.add_argument("--has_language", action="store_true", help="Whether the dataset has a language subdirectory layer (e.g., EN/CN).")
    parser.add_argument("--has_language", type=str2bool, default=False, help="Whether the dataset has a language subdirectory layer (e.g., EN/CN).")
    parser.add_argument("--process_function", type=str, default="process_single_parquet_conversation", help="Processing function to apply to each parquet file (e.g., process_single_parquet_conversation).")
    parser.add_argument("--workers", type=int, default=4, help="Number of parallel workers.")
    parser.add_argument("--image_key", type=str, default="image", help="Column name for image binary data.")
    parser.add_argument("--text_key", type=str, default="caption", help="Column name for text/conversations.")
    parser.add_argument("--id_key", type=str, default="id", help="Column name for sample ID.")
    
    args = parser.parse_args()
    
    cols_config = {
        'image': args.image_key,
        'text': args.text_key, # 通用文本列名，下游根据这个key去row里取值
        'id': args.id_key
    }

    process_dataset_recursively(
        args.input_path, 
        args.output_dir, 
        args.has_language,
        process_fun=globals()[args.process_function], 
        max_workers=args.workers,
        cols_config=cols_config
    )

"""
使用示例:

1. 对话数据（无语言分类）:
python extract_all_parquet.py \
  --input_path /path/main/STEM \
  --output_dir /path/processed \
  --process_function process_single_parquet_conversation \
  --workers 128

2. Caption数据（有语言分类）- 自动识别所有语言:
python extract_all_parquet.py \
  --input_path /path/main/sa1b \
  --output_dir /path/processed \
  --process_function process_single_parquet_caption \
  --has_language \
  --workers 128
"""