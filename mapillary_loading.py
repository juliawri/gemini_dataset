import os
import requests
from io import BytesIO
from PIL import Image

MAPILLARY_TOKEN = os.environ.get("MAPILLARY_TOKEN", "MLY|26321012380905674|7d34b0e855a44b0e2319f66699c7967e")


def load_from_mapillary(lat: float, lng: float, radius: int = 50) -> Image.Image | None:
    params = {
        'lat': lat,
        'lng': lng,
        'radius': radius,
        'limit': 1,
        'fields': 'id,thumb_2048_url,geometry,is_pano',
        'access_token': MAPILLARY_TOKEN
    }
    resp = requests.get('https://graph.mapillary.com/images', params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json().get('data', [])
    if not data:
        print(f'Mapillary: no image found within {radius}m of ({lat}, {lng})')
        return None
    item    = data[0]
    coords  = item['geometry']['coordinates']
    is_pano = item.get('is_pano', False)
    print(f'Mapillary: image {item["id"]} at ({coords[1]:.5f}, {coords[0]:.5f}), is_pano={is_pano}')
    img_resp = requests.get(item['thumb_2048_url'], timeout=15)
    img_resp.raise_for_status()
    image = Image.open(BytesIO(img_resp.content)).convert('RGB')
    return image

def pano_to_three_views(img: Image.Image):
    """Split pano into 3 horizontal views."""
    img = img.resize((1024, 512))
    w, h = img.size

    left = img.crop((0, 0, w // 3, h))
    center = img.crop((w // 3, 0, 2 * w // 3, h))
    right = img.crop((2 * w // 3, 0, w, h))

    return [left, center, right]


def three_views(lat: float, lng: float, radius: int = 50):
    params = {
        "lat": lat,
        "lng": lng,
        "radius": radius,
        "limit": 16,
        "fields": "id,thumb_2048_url,is_pano,geometry",
        "access_token": MAPILLARY_TOKEN
    }

    resp = requests.get(
        "https://graph.mapillary.com/images",
        params=params,
        timeout=10
    )
    resp.raise_for_status()

    data = resp.json().get("data", [])
    if not data:
        return []

    # soft preference: non-pano first
    img_meta = next(
        (i for i in data if not i.get("is_pano", False)),
        data[0]
    )

    img_url = img_meta.get("thumb_2048_url")
    if not img_url:
        return []

    img_resp = requests.get(img_url, timeout=10)
    img = Image.open(BytesIO(img_resp.content)).convert("RGB")

    return pano_to_three_views(img)