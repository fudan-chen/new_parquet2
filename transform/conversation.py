import json

DATA_SCHEMA_CONFIG = {
    # 定义 role键 和 content键 (按优先级排列)
    "role_keys": ["role", "from"],
    "content_keys": ["content", "value"],
    
    # role 映射internvl 训练要求格式
    "role_mapping": {
        "system": "system",

        "user": "user",
        "human": "user",

        "assistant": "assistant",
        "gpt": "assistant"
    },
    
    # 占位符定义
    "placeholder": {
        "hf_image_placeholder": "<image>\n",        # 原始数据中的图片占位符
        "vl_image_placeholder": "<IMG_CONTEXT>\n",  # internvl 的图片占位符
    }
}

def transform_single_line_conversation(raw_data, sample_id, image_meta, config):
    ph_config = config["placeholder"]
    
    # ---------------------------------------------------------
    # 步骤 1: 扁平提取 role 和 content ，形成一个干净的列表
    # ---------------------------------------------------------
    flat_items = []
    for item in raw_data:
        c = next((item[ck] for ck in config["content_keys"] if item.get(ck)), None)
        r = next((item[rk] for rk in config["role_keys"] if item.get(rk)), None)
        flat_items.append({"role": r, "content": c})

    if not flat_items:
        return {"id": sample_id, "messages": []}

    final_messages = []
    start_idx = 0

    # ---------------------------------------------------------
    # 步骤 2: 处理 System (Head)
    # ---------------------------------------------------------
    # 检查第0个是否是 system
    first_role = flat_items[0]["role"]
    # 如果 role 显式写了 system，或者它既不是 user 也不是 assistant 且在第一位
    if first_role in ["system"]:
        sys_content = flat_items[0]["content"]
        if sys_content and sys_content.strip(): # 只有内容非空才加
            final_messages.append({
                "role": "system",
                "content": sys_content
            })
        start_idx = 1 # 配对从索引 1 开始

    # ---------------------------------------------------------
    # 步骤 3: 成对处理，每次取 [i] 和 [i+1]。两个都有效才一起加入
    # ---------------------------------------------------------
    total_len = len(flat_items)
    
    # range(start, end, step): 步长为 2
    for i in range(start_idx, total_len - 1, 2):
        user_item = flat_items[i]      # 预设为 User
        assist_item = flat_items[i+1]  # 预设为 Assistant
        
        u_content = user_item["content"]
        a_content = assist_item["content"]

        # === 核心判断：只要有一个是空/None，这一对(Pair)就直接报废 ===
        if not u_content or not u_content.strip():
            continue
        if not a_content or not a_content.strip():
            continue

        # === 构建 User 消息 ===
        # 处理图片占位符
        final_u_content = u_content
        if ph_config["hf_image_placeholder"] in u_content:
            text_part = u_content.replace(ph_config["hf_image_placeholder"], ph_config["vl_image_placeholder"])
            final_u_content = [
                {"type": "image_url", "image_url": image_meta},
                {"type": "text", "text": text_part}
            ]
        
        final_messages.append({
            "role": "user",       # 强制修正位置 i 为 user
            "content": final_u_content
        })

        # === 构建 Assistant 消息 ===
        final_messages.append({
            "role": "assistant",  # 强制修正位置 i+1 为 assistant
            "content": a_content
        })

    return {
        "id": sample_id,
        "messages": final_messages
    }


if __name__ == "__main__":
    # ==========================================
    # 测试代码
    # ==========================================
    raw_input = [
    { "content": "You are a helpful assistant.", "from": None, "role": "system", "value": None },            # System

    { "content": "<image>\nBus count?", "from": None, "role": "user", "value": None },                       # Pair 1: User (Valid)
    { "content": "Six windows.", "from": None, "role": "assistant", "value": None },                         # Pair 1: Asst (Valid) -> KEEP
    
    { "content": "Describe wood building.", "from": None, "role": "user", "value": None },                   # Pair 2: User (Valid)
    { "content": None, "from": None, "role": "assistant", "value": None },                                   # Pair 2: Asst (Empty) -> DISCARD PAIR
    
    { "content": "test role fix", "from": None, "role": "", "value": None },                                 # Pair 3: User (Empty)
    { "content": "The vehicle is a bus.", "from": None, "role": "assistant", "value": None },                # Pair 3: Asst (Valid) -> DISCARD PAIR
    
    { "content": "Spanish text?", "from": None, "role": "user", "value": None },                             # Pair 4: User (Valid)
    { "content": "It says transportes.", "from": None, "role": "assistant", "value": None }                  # Pair 4: Asst (Valid) -> KEEP
    ]

    image_info = {"url": "test.jpg", "image_wh": [100, 100]}

    # 运行
    result = transform_single_line_conversation(raw_input, "test_sample", image_info, DATA_SCHEMA_CONFIG)
    print(json.dumps(result, indent=2, ensure_ascii=False))