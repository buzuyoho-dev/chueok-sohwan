"""대표 규칙(2026-12-16): 카드는 모든 장에 사진이 있어야 한다(마지막 질문 카드만 예외).
글만 있는 단색 카드는 색 3가지가 화면의 거의 전부를 차지하므로, 그 비율로 걸러낸다.
실측(12/15 주): 글 카드 0.05~0.11, 사진 카드 0.45 이상 → 기준 0.3."""
from collections import Counter
from PIL import Image

THRESHOLD = 0.3

def photo_ratio(path):
    im = Image.open(path).convert("RGB").resize((216, 270))
    px = im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata()
    c = Counter((r // 16, g // 16, b // 16) for r, g, b in px)
    return 1 - sum(n for _, n in c.most_common(3)) / (216 * 270)

def text_only_cards(paths):
    """마지막 장을 뺀 카드 중 사진이 없어 보이는 장의 번호(1부터) 목록."""
    return [i for i, p in enumerate(paths[:-1], 1) if photo_ratio(p) < THRESHOLD]
