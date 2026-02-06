#!/bin/bash
# generate_meta.sh - 生成 meta JSON 配置文件

# 1. 定义基础路径 (与 upload_to_oss.sh 保持一致)
LOCAL_BASE="/mnt/shared-storage-user/intern7shared/chensitao/datasets/Open-Bee/Honey-Data-15M/processed"
REMOTE_CONFIG="xsky"
BUCKET_NAME="chensitao"
REMOTE_BASE_PATH="open-multi-modal-dataset/cpt/Open-Bee/Honey-Data-15M"

# 2. 定义输出文件
OUTPUT_FILE="honey_data_15m_meta.json"

# 3. 定义 meta key 前缀
META_PREFIX="honey_data_15m_meta"

# 4. 执行 Python 脚本生成 meta JSON
echo "=========================================="
echo "开始生成 Meta JSON 配置文件"
echo "=========================================="
echo "本地目录: $LOCAL_BASE"
echo "远程配置: $REMOTE_CONFIG"
echo "Bucket: $BUCKET_NAME"
echo "远程路径: $REMOTE_BASE_PATH"
echo "输出文件: $OUTPUT_FILE"
echo "=========================================="
echo ""

python3 generate_meta_json.py \
    --local_base "$LOCAL_BASE" \
    --remote_config "$REMOTE_CONFIG" \
    --bucket_name "$BUCKET_NAME" \
    --remote_base_path "$REMOTE_BASE_PATH" \
    --output "$OUTPUT_FILE" \
    --meta_prefix "$META_PREFIX"

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Meta JSON 生成成功！"
    echo "📁 文件位置: $(pwd)/$OUTPUT_FILE"
else
    echo ""
    echo "❌ Meta JSON 生成失败"
    exit 1
fi