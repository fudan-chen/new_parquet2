# Parquet 数据处理工具

将 Parquet 中的图像和文本转换为 JSONL + Images 格式。

## 使用方法

### 1. 单独运行

```bash
# 对话数据
python3 extract_all_parquet.py \
  --input_path /path/to/dataset \
  --output_dir /path/to/output \
  --process_function process_single_parquet_conversation \
  --workers 32

# Caption 数据（有语言子目录 EN/CN）
python3 extract_all_parquet.py \
  --input_path /path/to/dataset \
  --output_dir /path/to/output \
  --process_function process_single_parquet_pretrain \
  --has_language True \
  --workers 32
```

**参数说明：**

| 参数 | 说明 |
|------|------|
| `--process_function` | `process_single_parquet_conversation` 或 `process_single_parquet_pretrain` |
| `--has_language` | 数据是否有语言子目录（EN/CN） |
| `--image_key` | 图片列名（默认 `image`） |
| `--text_key` | 文本列名（默认 `caption`） |

### 2. 批量处理

修改 `scripts/run_batch.sh` 中的配置：

```bash
INPUT_BASE="/path/to/parquet"   # 输入目录
OUTPUT_BASE="/path/to/output"   # 输出目录
CURRENT_MODE="conversation"     # conversation 或 caption
WORKERS=4
IMAGE_KEY="image"               # 图片列名
TEXT_KEY="caption"              # 文本列名
ID_KEY="id"                     # ID 列名
HAS_LANGUAGE="false"            # 是否有语言子目录（EN/CN）
```

运行：

```bash
bash scripts/run_batch.sh
```

`rjob`提交：

```bash
bash scripts/run_batch_rjob.sh
```

### 3. 上传到 OSS

```bash
bash scripts/upload_to_oss.sh
```

`rjob`提交：

```bash
bash scripts/upload_rjob.sh
```

### 4. 生成 Meta JSON

```bash
bash scripts/generate_meta.sh
```

## 输出结构

### 本地

```
OUTPUT_BASE/
└── DatasetName/
    ├── images/
    │   └── DatasetName__subdir.png
    └── jsonl/
        └── subdir__train-00000.jsonl
```

### OSS（仅上传 images）

```
s3://{BUCKET}/{REMOTE_PATH}/
└── DatasetName/
    └── images/
        └── *.png
```

## 扩展新的数据格式

以添加 interleaved 格式为例：

**Step 1**：在 `transform/` 下新建 `interleaved.py`

```python
def transform_single_line_interleaved(raw_data, sample_id, image_meta, config):
    # 实现转换逻辑，返回 {"id": ..., "messages": [...]}
    pass
```

**Step 2**：在 `process/` 下新建 `extract_parquet_interleaved.py`

复制 `extract_parquet_pretrain.py`，修改导入和调用：

```python
from transform import transform_single_line_interleaved
# 在处理函数中调用 transform_single_line_interleaved
```

**Step 3**：在 `process/__init__.py` 中导出

```python
from .extract_parquet_interleaved import process_single_parquet_interleaved
```

**Step 4**：使用

```bash
python3 extract_all_parquet.py \
  --process_function process_single_parquet_interleaved \
  ...
```
