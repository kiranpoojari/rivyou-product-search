from .models import Product


CATEGORY_ALIASES = {
    'smartphone': 'Smartphones',
    'smartphones': 'Smartphones',
    'phone': 'Smartphones',
    'charger': 'Chargers',
    'chargers': 'Chargers',
    'cover': 'Back Covers',
    'back cover': 'Back Covers',
    'back covers': 'Back Covers',
}


def resolve_category(query):
    return CATEGORY_ALIASES.get(query.lower().strip())


def score_tier1(product, query):
    # 1. Category match: 0.80 - 1.00 
    q = query.lower()
    tags = [t.lower() for t in (product.tags or [])]

    matching_tags = sum(1 for t in tags if q in t or t in q)
    tag_bonus = min(matching_tags * 0.05, 0.15)

    name_bonus = 0.03 if q in product.product_name.lower() else 0.0

    return round(min(0.80 + tag_bonus + name_bonus, 1.0), 4)


def score_tier2(product, query):
    # 2. Tag match but category doesn't match: 0.40 - 0.70
    q = query.lower()
    tags = [t.lower() for t in (product.tags or [])]

    exact_match = any(t == q for t in tags)
    partial_match = any(q in t or t in q for t in tags)

    if exact_match:
        base = 0.65
    elif partial_match:
        base = 0.50
    else:
        base = 0.40

    name_bonus = 0.03 if q in product.product_name.lower() else 0.0

    return round(min(base + name_bonus, 0.70), 4)


def score_tier3(product, query):
    # 3. Name / description match: 0.10 - 0.39
    q = query.lower()
    name = product.product_name.lower()
    desc = product.product_description.lower()

    score = 0.10

    if q in name:
        score += 0.20
    elif any(word in name for word in q.split()):
        score += 0.10

    if q in desc:
        score += 0.08
    elif any(word in desc for word in q.split()):
        score += 0.04

    return round(min(score, 0.39), 4)


def rank_reason_tier2(product, query):
    q = query.lower()
    tags = [t.lower() for t in (product.tags or [])]
    matched = [t for t in tags if q in t or t in q]
    tag_str = matched[0] if matched else query
    return f"Tag match ({tag_str})"


def search_products(query, limit=20, category_filter=None):
    q = query.strip()
    if not q:
        return [], 0

    qs = Product.objects.all()

    if category_filter:
        qs = qs.filter(category__iexact=category_filter)

    all_products = list(qs)
    q_lower = q.lower()

    matched_category = resolve_category(q_lower)

    tier1, tier2, tier3 = [], [], []

    for product in all_products:
        cat = product.category
        tags = [t.lower() for t in (product.tags or [])]
        name = product.product_name.lower()
        desc = product.product_description.lower()

        in_category = (matched_category and cat == matched_category) or (q_lower in cat.lower())
        in_tags = any(q_lower in t or t in q_lower for t in tags)
        in_name_or_desc = q_lower in name or q_lower in desc or any(
            word in name or word in desc for word in q_lower.split() if len(word) > 2
        )

        if in_category:
            tier1.append({
                'product': product,
                'score': score_tier1(product, q_lower),
                'reason': 'Category match',
            })
        elif in_tags:
            tier2.append({
                'product': product,
                'score': score_tier2(product, q_lower),
                'reason': rank_reason_tier2(product, q_lower),
            })
        elif in_name_or_desc:
            tier3.append({
                'product': product,
                'score': score_tier3(product, q_lower),
                'reason': 'Name/description match',
            })

    tier1.sort(key=lambda x: x['score'], reverse=True)
    tier2.sort(key=lambda x: x['score'], reverse=True)
    tier3.sort(key=lambda x: x['score'], reverse=True)

    ranked = tier1 + tier2 + tier3
    total = len(ranked)

    return ranked[:limit], total
