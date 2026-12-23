"""Local food travelers can try, and where it is common.

Content rules match the catalog: what a dish is and where it is usually eaten. No
restaurant names, prices or ratings; those change and must never be invented.
``photo`` is a key into the frontend's credited photo set, or empty when there is none.
"""

from dataclasses import dataclass
from typing import Literal

DishCategory = Literal['newari', 'street', 'meal', 'sweet', 'drink', 'mountain', 'tharu']
Diet = Literal['veg', 'meat', 'both']

CATEGORY_LABELS: dict[str, str] = {
    'newari': 'Newari food',
    'street': 'Street food',
    'meal': 'Everyday meals',
    'sweet': 'Sweets and snacks',
    'drink': 'Drinks',
    'mountain': 'Mountain food',
    'tharu': 'Tharu food',
}

VALLEY = ('kathmandu', 'patan', 'bhaktapur', 'kirtipur')
NEWAR_TOWNS = (*VALLEY, 'dhulikhel', 'bandipur')
EVERYWHERE = (*NEWAR_TOWNS, 'nagarkot', 'pokhara', 'chitwan', 'lumbini')


@dataclass(frozen=True)
class Dish:
    slug: str
    name: str
    category: DishCategory
    diet: Diet
    description: str
    where_note: str
    destinations: tuple[str, ...]
    local_name: str = ''
    occasion: str = ''
    photo: str = ''


DISHES: tuple[Dish, ...] = (
    Dish(
        'momo', 'Momo', 'street', 'both',
        'Dumplings filled with buffalo, chicken, pork or vegetables, served steamed, fried or in a '
        'spiced soup (jhol momo) with tomato and sesame chutney. They came from Tibet and are now '
        'Nepal’s favourite snack.',
        'Momo shops and stalls in every town, from tiny kitchens to tourist restaurants.',
        EVERYWHERE, photo='food-momo',
    ),
    Dish(
        'newari-khaja-set', 'Newari khaja set', 'newari', 'both',
        'A platter built around beaten rice (baji) with spiced grilled meat, roasted soybeans, '
        'black-eyed beans, potato pickle, egg and fresh ginger. Its festive form is called samay baji.',
        'Newari eateries in the old parts of Kathmandu, Patan, Bhaktapur and Kirtipur.',
        NEWAR_TOWNS, local_name='Samay baji', occasion='Served at festivals and family feasts.',
        photo='food-newari-khaja-set',
    ),
    Dish(
        'bara', 'Bara', 'newari', 'both',
        'A savoury pancake of ground black lentils, fried on a flat pan, eaten plain or topped with an '
        'egg or minced meat.',
        'Newari snack shops across the valley.',
        NEWAR_TOWNS, local_name='Wo', photo='food-bara',
    ),
    Dish(
        'chatamari', 'Chatamari', 'newari', 'both',
        'A thin rice-flour crepe cooked with toppings of minced meat, egg or vegetables, sometimes '
        'called Newari pizza.',
        'Newari eateries and food stalls, especially during festivals.',
        VALLEY, photo='food-chatamari',
    ),
    Dish(
        'choila', 'Choila', 'newari', 'meat',
        'Grilled buffalo meat tossed with mustard oil, garlic, ginger, chilli and spices, usually '
        'eaten with beaten rice.',
        'Newari eateries; it is part of most khaja sets.',
        NEWAR_TOWNS, local_name='Chhwela', photo='food-choila',
    ),
    Dish(
        'yomari', 'Yomari', 'sweet', 'veg',
        'A steamed rice-flour dumpling shaped like a fig or fish, filled with molasses and sesame or '
        'with sweetened milk solids.',
        'Newari sweet shops and homes, most of all in December.',
        VALLEY, occasion='Made for Yomari Punhi, the full moon in December.', photo='food-yomari',
    ),
    Dish(
        'juju-dhau', 'Juju dhau', 'sweet', 'veg',
        'The “king of curds”: rich, creamy sweetened yogurt set in clay pots. Bhaktapur is famous '
        'for it.',
        'Curd shops in Bhaktapur’s old city, and Newari shops across the valley.',
        ('bhaktapur', 'patan', 'kathmandu'), photo='food-juju-dhau',
    ),
    Dish(
        'kwati', 'Kwati', 'newari', 'veg',
        'A hearty soup of nine kinds of sprouted beans, believed to give strength during the monsoon.',
        'Homes and Newari eateries in August.',
        VALLEY, occasion='Eaten at Janai Purnima (Kwati Punhi) in August.', photo='food-kwati',
    ),
    Dish(
        'lakhamari', 'Lakhamari', 'sweet', 'veg',
        'A large, crisp, lightly sweet ring of fried dough, given as a gift at weddings and ceremonies.',
        'Newari sweet shops in the valley.',
        VALLEY, photo='food-lakhamari',
    ),
    Dish(
        'dal-bhat', 'Dal bhat', 'meal', 'both',
        'Rice with lentil soup, a vegetable curry, greens and pickles, sometimes with meat. It is '
        'what most Nepalis eat twice a day, and many places offer second helpings.',
        'Every restaurant, roadside hotel and trekking lodge.',
        (*EVERYWHERE, 'annapurna-region', 'everest-region', 'manang', 'mustang'), photo='food-dal-bhat',
    ),
    Dish(
        'thakali-set', 'Thakali set', 'meal', 'both',
        'Dal bhat in the style of the Thakali people of the Kali Gandaki valley: rice or buckwheat, '
        'black lentils with ghee, greens, gundruk and several pickles.',
        'Thakali restaurants in Pokhara, and lodges in Jomsom, Marpha and along the Annapurna routes.',
        ('mustang', 'pokhara', 'annapurna-region', 'kathmandu'),
    ),
    Dish(
        'sekuwa', 'Sekuwa', 'street', 'meat',
        'Chunks of marinated meat grilled on skewers over charcoal, with a smoky, spicy crust.',
        'Grill stalls and small restaurants, often in the evening.',
        ('kathmandu', 'patan', 'pokhara', 'chitwan', 'dhulikhel'), photo='food-sekuwa',
    ),
    Dish(
        'pani-puri', 'Pani puri', 'street', 'veg',
        'Crisp hollow puris filled with spiced potato and chickpeas, dipped in tangy, spicy water and '
        'eaten in one bite.',
        'Street carts in busy markets and outside colleges.',
        ('kathmandu', 'patan', 'pokhara', 'chitwan', 'lumbini'), photo='food-pani-puri',
    ),
    Dish(
        'chatpate', 'Chatpate', 'street', 'veg',
        'Puffed rice tossed with onion, chilli, coriander, lemon and spices, mixed to order and served '
        'in a paper cone.',
        'Street vendors in markets and near schools.',
        ('kathmandu', 'patan', 'bhaktapur', 'pokhara'),
    ),
    Dish(
        'laphing', 'Laphing', 'street', 'veg',
        'A cold, slippery noodle of Tibetan origin, served with chilli oil, garlic and vinegar.',
        'Small shops and stalls around Boudhanath.',
        ('kathmandu',),
    ),
    Dish(
        'sel-roti', 'Sel roti', 'sweet', 'veg',
        'A ring-shaped, slightly sweet bread of rice flour, deep fried until crisp outside and soft '
        'inside.',
        'Homes during festivals, and morning tea stalls.',
        EVERYWHERE, occasion='Made in large batches for Tihar and Dashain.', photo='food-sel-roti',
    ),
    Dish(
        'aloo-tama', 'Aloo tama', 'meal', 'veg',
        'A tangy curry of potatoes, fermented bamboo shoots and black-eyed beans.',
        'Nepali and Newari restaurants.',
        VALLEY, photo='food-aloo-tama',
    ),
    Dish(
        'gundruk', 'Gundruk', 'meal', 'veg',
        'Fermented and dried leafy greens, cooked into a sour soup or a pickle. A staple in the hills.',
        'Nepali home-style restaurants and Thakali sets.',
        (*VALLEY, 'pokhara', 'bandipur', 'annapurna-region'), photo='food-gundruk',
    ),
    Dish(
        'thukpa', 'Thukpa', 'mountain', 'both',
        'A Tibetan noodle soup with vegetables or meat, warming after a cold day on the trail.',
        'Tibetan restaurants around Boudhanath and lodges in the mountains.',
        ('kathmandu', 'pokhara', 'annapurna-region', 'everest-region', 'manang', 'mustang'), photo='food-thukpa',
    ),
    Dish(
        'sherpa-stew', 'Sherpa stew', 'mountain', 'both',
        'A thick stew of hand-pulled dough pieces, potatoes and vegetables, sometimes with meat.',
        'Lodges and tea houses in the Khumbu.',
        ('everest-region',), local_name='Shyakpa',
    ),
    Dish(
        'butter-tea', 'Butter tea', 'drink', 'veg',
        'Tea churned with butter and salt. Rich and savoury, it is drunk through the day in Sherpa '
        'and Tibetan homes.',
        'Tibetan cafes around Boudhanath and homes and lodges in the high mountains.',
        ('kathmandu', 'everest-region', 'annapurna-region', 'manang', 'mustang'), local_name='Po cha', photo='food-butter-tea',
    ),
    Dish(
        'masala-chiya', 'Milk tea', 'drink', 'veg',
        'Sweet black tea boiled with milk and often with ginger, cardamom or other spices.',
        'Tea stalls on almost every corner, and every lodge on the trail.',
        (*EVERYWHERE, 'annapurna-region', 'everest-region', 'manang', 'mustang'), local_name='Chiya', photo='food-masala-chiya',
    ),
    Dish(
        'lassi', 'Lassi', 'drink', 'veg',
        'A chilled yogurt drink, sweet or salted, sometimes topped with nuts or dried fruit.',
        'Lassi shops in the old bazaars and cafes.',
        ('kathmandu', 'patan', 'pokhara', 'lumbini'), photo='food-lassi',
    ),
    Dish(
        'dhikri', 'Dhikri', 'tharu', 'veg',
        'Steamed rolls of rice-flour dough, a Tharu staple eaten with chutney or curry.',
        'Tharu homes and community restaurants around Sauraha.',
        ('chitwan',), photo='food-dhikri',
    ),
    Dish(
        'ghonghi', 'Ghonghi', 'tharu', 'meat',
        'River snails cooked in a spicy curry, a favourite Tharu dish. Diners suck the meat from the '
        'shell.',
        'Tharu restaurants and homestays in Chitwan.',
        ('chitwan',),
    ),
)

DISHES_BY_SLUG: dict[str, Dish] = {dish.slug: dish for dish in DISHES}


# What each destination is best known for, shown first on its page.
SIGNATURE_DISHES: dict[str, tuple[str, ...]] = {
    'kathmandu': ('momo', 'newari-khaja-set', 'laphing', 'choila'),
    'patan': ('newari-khaja-set', 'yomari', 'chatamari', 'juju-dhau'),
    'bhaktapur': ('juju-dhau', 'newari-khaja-set', 'bara', 'yomari'),
    'kirtipur': ('newari-khaja-set', 'choila', 'bara', 'chatamari'),
    'pokhara': ('thakali-set', 'momo', 'sekuwa'),
    'dhulikhel': ('newari-khaja-set', 'momo', 'sekuwa'),
    'bandipur': ('newari-khaja-set', 'momo', 'dal-bhat'),
    'annapurna-region': ('dal-bhat', 'thakali-set', 'thukpa'),
    'everest-region': ('sherpa-stew', 'butter-tea', 'thukpa', 'dal-bhat'),
    'chitwan': ('dhikri', 'ghonghi', 'momo'),
    'manang': ('dal-bhat', 'thukpa', 'butter-tea'),
    'mustang': ('thakali-set', 'dal-bhat', 'thukpa', 'butter-tea'),
}


def dishes_for(destination_slug: str) -> list[Dish]:
    """Dishes common in a destination: its signature dishes first, then local specialities
    (dishes found in fewer places) before the ones eaten everywhere."""
    dishes = [dish for dish in DISHES if destination_slug in dish.destinations]
    signature = SIGNATURE_DISHES.get(destination_slug, ())

    def rank(dish: Dish) -> tuple[int, int]:
        return (signature.index(dish.slug) if dish.slug in signature else len(signature), len(dish.destinations))

    return sorted(dishes, key=rank)
