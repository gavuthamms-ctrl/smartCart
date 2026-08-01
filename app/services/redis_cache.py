import time

CACHE_STORE = {}

def get_cached_data(key: str):
    if key in CACHE_STORE:
        entry = CACHE_STORE[key]
        if time.time() < entry["expires_at"]:
            return entry["val"]
        else:
            del CACHE_STORE[key] # Expired
    return None

def set_cached_data(key: str, val, ttl: int = 300):
    CACHE_STORE[key] = {
        "val": val,
        "expires_at": time.time() + ttl
    }

def invalidate_cache_prefix(prefix: str):
    keys_to_del = [k for k in CACHE_STORE.keys() if k.startswith(prefix)]
    for k in keys_to_del:
        del CACHE_STORE[k]

def get_cdn_optimized_image(image_url: str) -> str:
    # Simulates serving images through Vercel's built-in CDN image optimizer
    if not image_url:
        return "/static/images/placeholder.jpg"
    if image_url.startswith("http"):
        return f"https://smartcart.vercel.app/_next/image?url={image_url}&w=640&q=75"
    return image_url
