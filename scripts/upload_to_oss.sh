#!/bin/bash

# 1. 定义基础路径
LOCAL_BASE="/mnt/shared-storage-user/intern7shared/chensitao/datasets/Open-Bee/Honey-Data-15M/processed"
REMOTE_CONFIG="xsky"
BUCKET_NAME="chensitao"
REMOTE_BASE_PATH="open-multi-modal-dataset/cpt/Open-Bee/Honey-Data-15M"
RCLONE_BIN="/mnt/shared-storage-user/chensitao/bin/rclone-bin"
TRANSFERS=250
CHECKERS=400

# 2. 定义类别列表 (对应你提供的七个路径名)
DATASETS=()
echo "正在扫描 $LOCAL_BASE 下的数据集目录..."

if [ -d "$LOCAL_BASE" ]; then
    for dir in "$LOCAL_BASE"/*; do
        if [ -d "$dir" ]; then
            # 获取目录名
            dataset_name=$(basename "$dir")
            DATASETS+=("$dataset_name")
        fi
    done
else
    echo "❌ 错误: 输入目录不存在: $LOCAL_BASE"
    exit 1
fi

# 检查是否找到数据集
if [ ${#DATASETS[@]} -eq 0 ]; then
    echo "❌ 未找到任何数据集子目录，请检查路径。"
    exit 1
else
    echo "✅ 发现 ${#DATASETS[@]} 个数据集: ${DATASETS[*]}"
    echo ""
fi

# 3. 循环处理每个类别
for dataset in "${DATASETS[@]}"; do
    echo "==============================================================="
    echo "开始上传类别: $dataset"
    echo "==============================================================="

    # 构造本地图片路径
    LOCAL_PATH="${LOCAL_BASE}/${dataset}/images"
    
    # 构造远程 OSS 路径 (格式: xsky:chensitao/路径/类别/images)
    REMOTE_PATH="${REMOTE_CONFIG}:${BUCKET_NAME}/${REMOTE_BASE_PATH}/${dataset}/images"

    # 检查本地目录是否存在
    if [ -d "$LOCAL_PATH" ]; then
        echo "本地路径: $LOCAL_PATH"
        echo "远程路径: $REMOTE_PATH"

        # 执行 rclone copy 命令
        $RCLONE_BIN copy "$LOCAL_PATH" "$REMOTE_PATH" \
            -v \
            --size-only \
            --no-traverse \
            --stats-one-line \
            --stats 30s \
            --transfers $TRANSFERS \
            --checkers $CHECKERS \
            --ignore-existing

        if [ $? -eq 0 ]; then
            echo "✅ 类别 $dataset 上传完成！"
        else
            echo "❌ 类别 $dataset 上传出现错误。"
        fi
    else
        echo "⚠️  警告: 本地目录 $LOCAL_PATH 不存在，跳过。"
    fi
    echo ""
done

echo "🎉 所有上传任务循环结束。"