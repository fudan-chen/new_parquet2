#!/usr/bin/env python3
"""
生成训练用的 meta JSON 配置文件
自动扫描处理后的数据集目录，统计 JSONL 文件行数，生成配置
"""

import json
import os
from pathlib import Path
import argparse


def count_jsonl_lines(jsonl_dir: Path) -> int:
    """
    统计目录下所有 JSONL 文件的总行数
    """
    total_lines = 0
    
    if not jsonl_dir.exists():
        return 0
    
    # 遍历所有 .jsonl 文件
    for jsonl_file in jsonl_dir.glob("*.jsonl"):
        try:
            with open(jsonl_file, 'r', encoding='utf-8') as f:
                lines = sum(1 for _ in f)
                total_lines += lines
                print(f"  📄 {jsonl_file.name}: {lines} 条")
        except Exception as e:
            print(f"  ⚠️  无法读取 {jsonl_file.name}: {e}")
    
    return total_lines


def generate_meta_json(local_base: str, remote_config: str, bucket_name: str, 
                       remote_base_path: str, output_file: str, 
                       meta_prefix: str = "dataset_meta"):
    """
    生成 meta JSON 配置文件
    
    Args:
        local_base: 本地处理后的数据根目录
        remote_config: rclone 配置名 (如 xsky)
        bucket_name: OSS bucket 名称
        remote_base_path: OSS 上的基础路径
        output_file: 输出的 JSON 文件路径
        meta_prefix: meta 中每个数据集的 key 前缀
    """
    local_base_path = Path(local_base)
    
    if not local_base_path.exists():
        print(f"❌ 错误: 本地目录不存在: {local_base}")
        return
    
    meta_dict = {}
    datasets = []
    
    # 扫描所有子目录
    for dataset_dir in sorted(local_base_path.iterdir()):
        if not dataset_dir.is_dir():
            continue
        
        dataset_name = dataset_dir.name
        jsonl_dir = dataset_dir / "jsonl"
        
        # 检查 jsonl 目录是否存在
        if not jsonl_dir.exists():
            print(f"⚠️  跳过 {dataset_name}: 未找到 jsonl 目录")
            continue
        
        print(f"\n📊 正在统计数据集: {dataset_name}")
        
        # 统计行数
        total_lines = count_jsonl_lines(jsonl_dir)
        
        if total_lines == 0:
            print(f"⚠️  跳过 {dataset_name}: 没有数据")
            continue
        
        # 构建 meta entry
        meta_key = f"{meta_prefix}_{dataset_name}"
        meta_dict[meta_key] = {
            "sample_ratio": 1.0,
            "annotation": str(jsonl_dir) + "/",  # 添加尾部斜杠
            "media_root": f"{remote_config}:s3://{bucket_name}/{remote_base_path}/{dataset_name}/images/",
            "length": total_lines
        }
        
        datasets.append(dataset_name)
        print(f"✅ {dataset_name}: {total_lines} 条数据")
    
    # 写入 JSON 文件
    output_path = Path(output_file)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(meta_dict, f, ensure_ascii=False, indent=4)
    
    print(f"\n{'='*60}")
    print(f"🎉 Meta JSON 生成完成！")
    print(f"📁 输出文件: {output_path.absolute()}")
    print(f"📦 包含数据集: {len(datasets)} 个")
    print(f"📊 数据集列表: {', '.join(datasets)}")
    
    # 统计总数据量
    total_samples = sum(entry["length"] for entry in meta_dict.values())
    print(f"📈 总数据量: {total_samples:,} 条")
    print(f"{'='*60}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="生成训练用的 meta JSON 配置文件")
    parser.add_argument("--local_base", type=str, required=True, help="本地处理后的数据根目录 (例如: /path/to/processed)")
    parser.add_argument("--remote_config", type=str, default="xsky", help="rclone 配置名 (默认: xsky)")
    parser.add_argument("--bucket_name", type=str, required=True, help="OSS bucket 名称")
    parser.add_argument("--remote_base_path", type=str, required=True, help="OSS 上的基础路径 (例如: open-multi-modal-dataset/cpt/dataset-name)")
    parser.add_argument("--output", type=str, default="meta.json", help="输出的 JSON 文件路径 (默认: meta.json)")
    parser.add_argument("--meta_prefix", type=str, default="dataset_meta", help="meta 中每个数据集的 key 前缀 (默认: dataset_meta)")
    
    args = parser.parse_args()
    
    generate_meta_json(
        local_base=args.local_base,
        remote_config=args.remote_config,
        bucket_name=args.bucket_name,
        remote_base_path=args.remote_base_path,
        output_file=args.output,
        meta_prefix=args.meta_prefix
    )
"""
python3 generate_meta_json.py \
    --local_base "/mnt/shared-storage-user/intern7shared/chensitao/datasets/Open-Bee/Honey-Data-15M/processed" \
    --bucket_name "chensitao" \
    --remote_base_path "open-multi-modal-dataset/cpt/Open-Bee/Honey-Data-15M" \
    --output "honey_data_15m_meta.json" \
    --meta_prefix "honey_data_15m_meta"
"""