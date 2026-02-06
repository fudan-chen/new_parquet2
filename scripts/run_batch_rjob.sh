timestamp=$(date +"%Y%m%d-%H%M")
CPUS=32
GPUS=0
rjob submit \
    --name=parquet-extract-${timestamp} \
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
    # pip install /mnt/shared-storage-user/gaozhangwei/workspace_glx/petrel-oss-sdk-2.3.24.tar.gz -i http://mirrors.i.h.pjlab.org.cn/pypi/simple/ --trusted-host mirrors.i.h.pjlab.org.cn
    cd /mnt/shared-storage-user/chensitao/data_analysis_tools/parquet_process_image_jsonl

    export N_WORKERS='${CPUS}'
    bash run_batch.sh
    '