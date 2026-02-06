timestamp=$(date +"%Y%m%d-%H%M")
CPUS=32
GPUS=0
rjob submit \
    --name=images-upload-s3-${timestamp} \
    --namespace ailab-puyuvlm \
    --memory=300000 --charged-group=puyuvlm_gpu --cpu=${CPUS} --gpu=${GPUS} \
    --private-machine=group \
    --image registry.h.pjlab.org.cn/ailab-puyu-puyu_gpu/xtuner:pt28_20250911_6652194 \
    --mount=gpfs://gpfs1/gaozhangwei:/mnt/shared-storage-user/gaozhangwei \
    --mount=gpfs://gpfs1/intern7shared:/mnt/shared-storage-user/intern7shared \
    --mount=gpfs://gpfs1/songdemin:/mnt/shared-storage-user/songdemin \
    --mount=gpfs://gpfs1/intern-multi-modal-delivery:/mnt/shared-storage-user/intern-multi-modal-delivery \
    --mount=gpfs://gpfs1/puyullmgpu-shared:/mnt/shared-storage-user/puyullmgpu-shared \
    --mount=gpfs://gpfs1/chensitao:/mnt/shared-storage-user/chensitao \
    --gang-start=true \
    -e DISTRIBUTED_JOB=true \
    -- bash -c '
    pip install pyarrow decord boto3 -i http://mirrors.i.h.pjlab.org.cn/pypi/simple/ --trusted-host mirrors.i.h.pjlab.org.cn

    RCLONE_BIN="/mnt/shared-storage-user/chensitao/bin/rclone-bin"
    export RCLONE_CONFIG="/mnt/shared-storage-user/chensitao/config/rclone.conf"
    export PATH="/mnt/shared-storage-user/chensitao/bin:$PATH"

    if [ ! -x "$RCLONE_BIN" ]; then
        echo "正在尝试为 rclone 添加执行权限..."
        chmod +x "$RCLONE_BIN"
    fi

    echo "export RCLONE_CONFIG=\"/mnt/shared-storage-user/chensitao/config/rclone.conf\"" >> ~/.bashrc
    echo "export PATH=\"/mnt/shared-storage-user/chensitao/bin:\$PATH\"" >> ~/.bashrc

    cd /mnt/shared-storage-user/chensitao/data_analysis_tools/parquet_process_image_jsonl
    bash upload_to_oss.sh
    '

