from io import BytesIO
from PIL import Image
import base64
import os
import numpy as np
from pathlib import Path

EXT_MAP = {
    'JPEG': '.jpg',
    'PNG': '.png',
    'WEBP': '.webp',
    'GIF': '.gif',
    'TIFF': '.tif',
    'BMP': '.bmp'
}

def ensure_dir(p: str):
    Path(p).mkdir(parents=True, exist_ok=True)

def get_image_bytes(img_data):
    try:
        if img_data is None:
            return None
        
        # --- 调试：如果识别失败，打印前100个字符看看是什么 ---
        def debug_info(data):
            t = type(data)
            sample = str(data)[:100]
            return f"Type: {t}, Data: {sample}"

        # 处理 dict 的情况
        if isinstance(img_data, dict):
            return img_data.get('bytes') or img_data.get('data')
        # 处理 bytes 的情况
        elif isinstance(img_data, (bytes, bytearray)):
            return bytes(img_data)
        # --- 兼容 numpy.ndarray 和 list ---
        elif isinstance(img_data, (list, np.ndarray)) and len(img_data) > 0:
            first_item = img_data[0]
            if isinstance(first_item, dict):
                return first_item.get('bytes') or first_item.get('data')
            elif isinstance(first_item, (bytes, bytearray)):
                return bytes(first_item)
        # 处理 Base64 字符串
        elif isinstance(img_data, str):
            if "base64," in img_data:
                img_data = img_data.split("base64,")[-1]
            return base64.b64decode(img_data)
        
        # 如果走到这里还没返回，说明格式完全没对上
        # print(f"Unrecognized img_data format: {debug_info(img_data)}")
        return None
    except Exception as e:
        return None

# ---------------------------------------------
# 根据parquet文件确定图片后缀
# ---------------------------------------------
def save_image_auto_format(sample_id, img_bytes, image_dir):
    """
    智能保存：
    1. 检测格式。
    2. 如果无需转换（格式正确且非透明），直接写字节流（速度快10倍）。
    3. 仅在必要时（如RGBA转RGB）进行重编码（速度慢但兼容性好）。
    """
    if not img_bytes:
    # 这种情况通常是 get_image_bytes 没提取出内容
        return None, None, 0, 0

    try:
        # 1. 轻量级打开 (Pillow 只读头信息)
        img = Image.open(BytesIO(img_bytes))
        original_format = img.format if img.format else 'JPEG'
        
        # 2. 确定后缀
        ext = EXT_MAP.get(original_format.upper(), '.jpg')
        
        # 3. 生成路径
        img_path_rel = sample_id
        img_path_rel = img_path_rel.replace('/', '_').replace('\\', '_')
        filename = os.path.splitext(img_path_rel)[0] + ext
            
        image_path = os.path.join(image_dir, filename)

        # 4. 判断是否需要转换
        need_convert = False
        target_format = original_format
        
        # 规则：最终想要存成 jpg
        if ext == '.jpg' or original_format.upper() == 'JPEG':
            target_format = 'JPEG'
            # 只有当模式不兼容时才需要转换
            if img.mode != 'RGB':
                need_convert = True
        
        # 5. 执行保存
        if not need_convert:
            # 是 JPEG 且它是 RGB，或者它是 PNG 且允许存 PNG
            # 直接把原始 bytes 写入磁盘，跳过 Pillow 的编码过程
            with open(image_path, "wb") as f:
                f.write(img_bytes)
            
            # 为了获取宽高，这里才需要加载一下，但比 save 快得多
            w, h = img.size
            return image_path, filename, w, h
            
        else:
            # 必须进行图像处理 (RGBA -> RGB)
            if img.mode in ('RGBA', 'LA'):
                background = Image.new('RGB', img.size, (255, 255, 255))
                background.paste(img, mask=img.split()[-1])
                img = background
            elif img.mode != 'RGB':
                img = img.convert('RGB')
            
            img.save(image_path, format=target_format)
            return image_path, filename, img.width, img.height

    except Exception as e:
        # 报错 "cannot identify image file"
        # 说明 img_bytes 虽然有值，但不是合法的图片二进制流（损坏的文件头）
        print(f"Pillow Error for {sample_id}: {e} (Bytes length: {len(img_bytes)})")
        return None, None, 0, 0