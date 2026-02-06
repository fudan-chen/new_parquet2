#!/bin/bash

# 1. 定义基础路径
INPUT_BASE="/mnt/shared-storage-user/intern7shared/chensitao/datasets/mvp-lab/LLaVA-OneVision-1.5-Mid-Training-85M2/main"
OUTPUT_BASE="/mnt/shared-storage-user/intern7shared/chensitao/datasets/mvp-lab/LLaVA-OneVision-1.5-Mid-Training-85M2/processed"
# INPUT_BASE="/mnt/shared-storage-user/intern7shared/chensitao/datasets/mvp-lab/LLaVA-OneVision-1.5-Instruct-Data2/main"
# OUTPUT_BASE="/mnt/shared-storage-user/intern7shared/chensitao/datasets/mvp-lab/LLaVA-OneVision-1.5-Instruct-Data2/processed"
HAS_LANGUAGE="false" 
WORKERS=${N_WORKERS:-4} # 默认使用 4 个进程，可以通过环境变量 N_WORKERS 来覆盖
echo "当前使用的进程数 (WORKERS): $WORKERS"

# 2. 配置数据列名 (根据hf数据集列名配置)
IMAGE_KEY="image"
TEXT_KEY="caption" # caption 用 "caption"，对话用 "conversations" (具体列名)
ID_KEY="id"

# 3. 确定处理数据格式
# 设置任务模式: "caption" 或 "conversation"
CURRENT_MODE="caption" 

declare -A TASK_MAP # 声明一个关联数组 (Dict)

# ===定义支持的模式和对应的函数名===
TASK_MAP["caption"]="process_single_parquet_pretrain"
TASK_MAP["conversation"]="process_single_parquet_conversation"

# 自动获取对应的函数名
PROCESS_FUNCTION="${TASK_MAP[$CURRENT_MODE]}"

# 4. 自动获取数据集列表 (递归检查子目录下是否包含 parquet 文件)
DATASETS=()
echo "正在扫描 $INPUT_BASE 下的数据集目录..."

if [ -d "$INPUT_BASE" ]; then
    for dir in "$INPUT_BASE"/*; do
        if [ -d "$dir" ]; then
            # 使用 find 命令递归查找该目录下是否存在 .parquet 文件
            # -name "*.parquet": 查找名字匹配的文件
            # -print -quit: 找到第一个匹配的文件后打印并立即停止（为了提高速度，不需要找全所有的）
            # grep -q .: 如果 find 有输出（找到了文件），grep 返回 0（真）
            
            if find "$dir" -name "*.parquet" -print -quit | grep -q .; then
                # 获取目录名 (例如 a, b)
                dataset_name=$(basename "$dir")
                DATASETS+=("$dataset_name")
                # echo "  [√] 添加: $dataset_name (包含 parquet)"
            else
                # echo "  [x] 跳过: $(basename "$dir") (未发现 parquet)"
                : 
            fi
        fi
    done
    # echo "✅ 发现 ${#DATASETS[@]} 个数据集: ${DATASETS[*]}"
else
    echo "❌ 错误: 输入目录不存在: $INPUT_BASE"
    exit 1
fi

# 5. 循环处理每个数据集
for dataset in "${DATASETS[@]}"; do
    echo "=========================================="
    echo "正在处理数据集: $dataset (自动识别所有语言)"
    echo "=========================================="

    CURRENT_INPUT="${INPUT_BASE}/${dataset}"

    # 执行 Python 脚本（带 --has_language 参数）
    # 脚本会自动遍历所有语言子目录（EN/CN等）
    python3 extract_all_parquet.py \
      --input_path "$CURRENT_INPUT" \
      --output_dir "$OUTPUT_BASE" \
      --process_function "$PROCESS_FUNCTION" \
      --has_language "$HAS_LANGUAGE" \
      --workers "$WORKERS" \
      --image_key "$IMAGE_KEY" \
      --text_key "$TEXT_KEY" \
      --id_key "$ID_KEY"

    # 检查上一步是否执行成功
    if [ $? -eq 0 ]; then
        echo "✅ $dataset 处理完成"
    else
        echo "❌ $dataset 处理失败"
    fi
    
    echo ""
done

echo "🎉 所有任务处理完成。"