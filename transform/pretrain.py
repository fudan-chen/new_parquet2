import json

DATA_SCHEMA_CONFIG_PRETRAIN = {
    # 占位符定义
    "placeholder": {
        "hf_image_placeholder": "<image>\n",        # 原始数据中的图片占位符
        "vl_image_placeholder": "<IMG_CONTEXT>\n",  # internvl 的图片占位符
    }
}

def transform_single_line_caption(raw_data, sample_id, image_meta, config):
    ph_config = config["placeholder"]
    caption = raw_data

    if ph_config["hf_image_placeholder"] in caption:
        text_part = caption.replace(ph_config["hf_image_placeholder"], ph_config["vl_image_placeholder"])
    else:
        text_part = ph_config["vl_image_placeholder"] + caption

    pretrain_content = [
        {"type": "image_url", "image_url": image_meta},
        {"type": "text", "text": text_part}
    ]

    final_messages = [{
        "role": "pretrain",
        "content": pretrain_content
    }]

    return {
        "id": sample_id,
        "messages": final_messages
    }