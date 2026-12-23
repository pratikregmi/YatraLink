"""YatraOne must-visit place guides.

Editorial guides written by YatraOne, not traveler stories. Content rules match the
explore catalog: well-established facts only. No prices, fees, ratings, visitor numbers
or claims about current conditions; readers are told to check permits, fees and
conditions before they travel.

Body format (rendered by the frontend): paragraphs separated by a blank line,
`## ` starts a heading, `- ` starts a bullet point.

`photos` are keys of the credited photos bundled with the frontend; the first is the cover.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class GuideContent:
    slug: str
    title: str
    excerpt: str
    destination_slug: str
    place_slug: str | None
    photos: tuple[str, ...]
    body: str


GUIDES: tuple[GuideContent, ...] = (
    GuideContent(
        slug='guide-swayambhunath',
        title='Swayambhunath: the hilltop stupa watching over Kathmandu',
        excerpt='Climb to one of the oldest Buddhist sites in the valley for prayer flags, painted eyes and wide views over Kathmandu.',
        destination_slug='kathmandu',
        place_slug='swayambhunath',
        photos=('kathmandu', 'kathmandu-durbar-square', 'thamel'),
        body="""Swayambhunath sits on a hill on the western edge of Kathmandu. Its white dome and gilded tower, painted with the watchful eyes of the Buddha, can be seen from much of the city. Many visitors know it as the Monkey Temple because of the monkeys that live on the hill.

## What to see
- The main stupa, ringed by prayer wheels and draped in prayer flags.
- Shrines and temples around the stupa, used by both Buddhists and Hindus.
- The long stone stairway on the eastern side, the traditional way up.
- Views across the Kathmandu Valley from the hilltop.

## How to visit
Walk around the stupa clockwise, the way local pilgrims do, and spin the prayer wheels with your right hand. Mornings are a good time to see the site in daily use. Keep food out of sight: the monkeys are quick to grab it.

## Getting there
It is a short taxi ride from Thamel or central Kathmandu, and some travelers walk. The site is part of the Kathmandu Valley UNESCO World Heritage Site and has an entry fee for foreign visitors; check the current amount before you go.

## Local tip
A local guide can explain the symbols around the stupa and the stories behind the smaller shrines, which most visitors walk past without noticing.""",
    ),
    GuideContent(
        slug='guide-boudhanath',
        title='Boudhanath: walking the kora at the great stupa',
        excerpt='One of the largest stupas in the world and a centre of Tibetan Buddhist life in Nepal, best felt at dusk.',
        destination_slug='kathmandu',
        place_slug='boudhanath',
        photos=('boudhanath', 'kathmandu'),
        body="""Boudhanath is one of the largest stupas in the world and the heart of Tibetan Buddhist culture in Nepal. Monasteries, shops and rooftop cafés ring the great white dome in a wide circular square.

## What to see
- The stupa itself, with its painted eyes and strings of prayer flags.
- Monasteries in the lanes around the square, many of which welcome respectful visitors.
- The kora, the clockwise walk around the stupa, especially busy in the early morning and at dusk.

## How to visit
Join the flow of pilgrims and walk clockwise. Ask before photographing monks or people at prayer, and remove your shoes where asked inside monasteries.

## Good to know
The stupa was damaged in the 2015 earthquake and has since been restored. It is part of the Kathmandu Valley UNESCO World Heritage Site, and there is an entry fee for foreign visitors.""",
    ),
    GuideContent(
        slug='guide-pashupatinath',
        title='Pashupatinath: Nepal’s most sacred Hindu temple',
        excerpt='A temple complex on the banks of the Bagmati River, dedicated to Lord Shiva and central to Hindu life in Nepal.',
        destination_slug='kathmandu',
        place_slug='pashupatinath',
        photos=('pashupatinath', 'kathmandu'),
        body="""Pashupatinath is a large temple complex on the banks of the Bagmati River in eastern Kathmandu, dedicated to Shiva. It is one of the most important Hindu pilgrimage sites in the world.

## What to see
- The main temple, with its gilded roofs. Entry to the main temple is for Hindus only; visitors can see it from the surrounding area and the opposite riverbank.
- Smaller shrines, terraces and lingams spread across the complex.
- Sadhus, holy men who live in and around the temple area.

## Be respectful
The ghats along the river are used for cremations. This is a place of grief and ritual for families: watch quietly from a distance and do not photograph mourners.

## When to go
The complex is busiest during Maha Shivaratri, a major Shiva festival in February or March. It is part of the Kathmandu Valley UNESCO World Heritage Site, and there is an entry fee for foreign visitors.

## Local tip
A local guide can explain the rituals you will see, which makes the visit far more meaningful and helps you stay respectful.""",
    ),
    GuideContent(
        slug='guide-patan-durbar-square',
        title='Patan Durbar Square: the city of fine arts',
        excerpt='Stone temples, a royal palace turned museum and Newar craft traditions, just across the river from Kathmandu.',
        destination_slug='patan',
        place_slug='patan-durbar-square',
        photos=('patan', 'krishna-mandir', 'patan-museum', 'golden-temple'),
        body="""Patan, also called Lalitpur, is one of the three old royal cities of the Kathmandu Valley. Its Durbar Square is packed with temples and courtyards and is known for some of the finest Newar architecture and craftsmanship in Nepal.

## What to see
- Krishna Mandir, a stone temple in the shikhara style with carvings from the Hindu epics.
- The Patan Museum in the old royal palace, known for its collection of religious art and its restored courtyard.
- The Golden Temple (Hiranya Varna Mahavihar), a Buddhist monastery a short walk north of the square.
- Workshops in the surrounding lanes, where metalwork and woodcarving traditions continue.

## How to visit
Give yourself time to wander the lanes and courtyards around the square, not just the square itself. The square is part of the Kathmandu Valley UNESCO World Heritage Site and has an entry fee for foreign visitors.

## Getting there
Patan is just south of the Bagmati River, a short taxi ride from central Kathmandu.""",
    ),
    GuideContent(
        slug='guide-bhaktapur',
        title='Bhaktapur: medieval squares, pottery and the Nyatapola',
        excerpt='Brick lanes, temple squares and potters at their wheels in the best preserved of the valley’s old royal cities.',
        destination_slug='bhaktapur',
        place_slug='bhaktapur-durbar-square',
        photos=('bhaktapur', 'nyatapola-temple', 'pottery-square', 'dattatreya-square'),
        body="""Bhaktapur, east of Kathmandu, is the best preserved of the three old royal cities of the valley. Much of the old town is closed to most traffic, which makes it a pleasure to explore on foot.

## The squares
- Bhaktapur Durbar Square, with the Palace of 55 Windows and the Golden Gate.
- Taumadhi Square, home to the Nyatapola Temple, a five-storey pagoda and one of the tallest temples in Nepal.
- Pottery Square, where potters shape and dry clay pots in the open.
- Dattatreya Square in Tachupal Tole, one of the oldest parts of the city.

## Food to try
Bhaktapur is famous for juju dhau, a rich, sweet curd sold in clay pots around the squares.

## Good to know
The city is part of the Kathmandu Valley UNESCO World Heritage Site, and foreign visitors pay an entry fee to the old town. Some buildings were damaged in the 2015 earthquake and restoration work may be ongoing.

## Local tip
Stay into the evening if you can. Once the day visitors leave, the squares fill with local life.""",
    ),
    GuideContent(
        slug='guide-nagarkot-changu-narayan',
        title='Nagarkot and Changu Narayan: Himalayan sunrise and an ancient temple',
        excerpt='Watch the sun rise over the mountains from the valley rim, then walk down to one of the oldest temples in the valley.',
        destination_slug='nagarkot',
        place_slug='nagarkot-view-tower',
        photos=('nagarkot-view-tower', 'nagarkot'),
        body="""Nagarkot is a hill village on the eastern rim of the Kathmandu Valley, known for sunrise views over the Himalaya. Changu Narayan, one of the oldest temples in the valley, stands on a ridge not far away.

## Sunrise at Nagarkot
On clear mornings you can see a long stretch of snow peaks along the northern horizon. Most visitors stay overnight so they can be at a viewpoint before dawn. Views depend on the weather: the clearest skies are usually in autumn and winter.

## Changu Narayan
The Changu Narayan Temple is dedicated to Vishnu and is famous for its stone and wood carvings. It is part of the Kathmandu Valley UNESCO World Heritage Site, and there is an entry fee for foreign visitors.

## Walking between them
A popular half-day walk leads from Nagarkot down through villages and terraced fields to Changu Narayan. A local guide helps with the route, which is not always signposted.""",
    ),
    GuideContent(
        slug='guide-pokhara-phewa-lake',
        title='Pokhara: Phewa Lake, the Peace Pagoda and mountain views',
        excerpt='A relaxed lakeside city with boats, viewpoints and the Annapurna range on the skyline.',
        destination_slug='pokhara',
        place_slug='phewa-lake',
        photos=('pokhara', 'world-peace-pagoda', 'sarangkot', 'davis-falls'),
        body="""Pokhara is Nepal’s main lakeside city and the gateway to the Annapurna region. On clear days, Machapuchare and the Annapurna range rise above the town.

## What to do
- Take a boat on Phewa Lake to the small island temple of Tal Barahi.
- Visit the World Peace Pagoda on the hill above the southern shore, reachable by a walk or a boat and a short climb.
- Watch sunrise from Sarangkot, a hilltop viewpoint that is also a well-known paragliding launch site.
- See Davis Falls, where a stream disappears into a deep gorge.

## When to go
Autumn (October to November) and spring (March to May) usually bring the clearest mountain views. Summer is the monsoon season, when clouds often hide the peaks.

## Getting there
Pokhara is reachable by tourist bus or by road from Kathmandu, and by domestic flights.""",
    ),
    GuideContent(
        slug='guide-poon-hill',
        title='Poon Hill: a short trek to a big Himalayan sunrise',
        excerpt='A few days of walking through villages and rhododendron forest to one of Nepal’s best-loved mountain viewpoints.',
        destination_slug='annapurna-region',
        place_slug='poon-hill',
        photos=('poon-hill', 'ghandruk', 'annapurna-region'),
        body="""Poon Hill is a viewpoint above the village of Ghorepani in the Annapurna region. Trekkers climb it before dawn to watch the sun light up the peaks of the Dhaulagiri and Annapurna ranges.

## The trek
The Poon Hill trek is one of the shortest popular treks in Nepal, usually done over a few days from the Pokhara side. Trails pass through stone villages, terraced hills and forests of rhododendron, which bloom in spring. Many routes include Ghandruk, a large Gurung village.

## Permits and guides
Trekking in the Annapurna Conservation Area needs permits, and Nepal’s rules on trekking with a licensed guide have changed in recent years. Check the current requirements before you go. A local guide or porter can arrange permits and lodges and knows the trail.

## When to go
Autumn and spring usually bring the clearest views. Mornings on the viewpoint are cold, so bring warm layers.""",
    ),
    GuideContent(
        slug='guide-everest-base-camp',
        title='Everest Base Camp: trekking into the Khumbu',
        excerpt='The classic high-altitude trek through Sherpa villages and monasteries to the foot of the world’s highest mountain.',
        destination_slug='everest-region',
        place_slug='everest-base-camp',
        photos=('everest-base-camp', 'namche-bazaar', 'tengboche-monastery', 'kala-patthar', 'everest-region'),
        body="""The trek to Everest Base Camp follows the Dudh Koshi valley into the Khumbu, home of the Sherpa people, inside Sagarmatha National Park, a UNESCO World Heritage Site.

## Along the way
- Namche Bazaar, the main trading town of the region and the usual stop for acclimatisation.
- Tengboche Monastery, with views of Ama Dablam and Everest on clear days.
- Kala Patthar, a high viewpoint above Gorak Shep, climbed for a close view of Everest.
- Base Camp itself, at the foot of the Khumbu Icefall.

## Altitude
The route climbs high above 5,000 metres. Ascend slowly, include rest days, and learn the signs of altitude sickness. If symptoms get worse, go down.

## Planning
Most trekkers start with a flight to Lukla, which is often delayed by weather, so keep spare days. Permits are required. An experienced guide and porter make the trek safer and support local families in the region.""",
    ),
    GuideContent(
        slug='guide-chitwan',
        title='Chitwan National Park: rhinos, jungle and Tharu culture',
        excerpt='Nepal’s first national park, in the lowland Terai, home to one-horned rhinos and a rich Tharu culture.',
        destination_slug='chitwan',
        place_slug='chitwan-national-park',
        photos=('chitwan', 'sauraha', 'tharu-village'),
        body="""Chitwan National Park lies in the subtropical lowlands of southern Nepal. It was Nepal’s first national park and is a UNESCO World Heritage Site.

## Wildlife
The park is known for the greater one-horned rhinoceros. It is also home to the Bengal tiger, sloth bears, deer, gharial and mugger crocodiles, and hundreds of bird species. Tigers are rarely seen; rhinos and birds are much more likely.

## Ways to explore
- Jeep safaris and canoe trips on the Rapti River.
- Guided jungle walks, which must be done with licensed nature guides.
- Birdwatching, best in the early morning.

## Tharu culture
The Tharu people have lived in the Terai for generations. Villages near Sauraha show traditional mud houses and wall art, and cultural programmes share Tharu dance and music.

## When to go
October to March is the most comfortable time. Summer is hot and humid, followed by the monsoon.""",
    ),
    GuideContent(
        slug='guide-lumbini',
        title='Lumbini: the birthplace of the Buddha',
        excerpt='A peaceful pilgrimage site with the Maya Devi Temple, the Ashoka Pillar and monasteries built by Buddhist communities from around the world.',
        destination_slug='lumbini',
        place_slug='maya-devi-temple',
        photos=('lumbini', 'ashoka-pillar', 'lumbini-monastic-zone'),
        body="""Lumbini, in the plains of southern Nepal, is revered as the birthplace of Siddhartha Gautama, the Buddha. It is a UNESCO World Heritage Site and a major pilgrimage destination.

## What to see
- The Maya Devi Temple, built over the traditional site of the Buddha’s birth.
- The Ashoka Pillar, raised by the Mauryan emperor Ashoka, whose inscription records his visit to Lumbini.
- The sacred pool beside the temple, where tradition says the Buddha’s mother bathed.
- The Monastic Zone, with temples and monasteries built by Buddhist communities from many countries.

## How to visit
The site is large and quiet. Cycling or a rickshaw is a pleasant way to move between monasteries. Dress modestly and remove your shoes where asked.

## When to go
October to March is the most comfortable time. Buddha Jayanti, the Buddha’s birthday, brings pilgrims and celebrations in spring.""",
    ),
    GuideContent(
        slug='guide-bhaktapur-evening',
        title='An evening in Bhaktapur: Taumadhi Square and the Nyatapola',
        excerpt='Stay after the day visitors leave, when the temple steps fill with locals and the potters finish their work.',
        destination_slug='bhaktapur',
        place_slug='nyatapola-temple',
        photos=('nyatapola-temple', 'pottery-square', 'food-juju-dhau'),
        body="""Most visitors see Bhaktapur in the middle of the day. Late afternoon and early evening show a quieter, more local side of the old city.

## Taumadhi Square
The Nyatapola Temple rises five tiers above Taumadhi Square. It was built in the early 18th century during the reign of King Bhupatindra Malla, and pairs of stone guardians line the stairway up to it. In the evening the temple steps become a meeting place, and the neighbouring Bhairavnath Temple is busy with worshippers.

## Pottery Square
A short walk away, potters work at their wheels and dry rows of clay pots in the open. Late in the day you can watch the last pieces being shaped and stacked for firing.

## Something sweet
Before you leave, try juju dhau, Bhaktapur’s famous sweet curd, served in a small clay pot.

## Good to know
- Foreign visitors pay an entry fee to the old town. Keep your ticket, as it may be checked again.
- The lanes are mostly closed to traffic, so plan to walk between the squares.
- Be respectful around active temples, and ask before photographing people at worship.""",
    ),
    GuideContent(
        slug='guide-phewa-lake-morning',
        title='A morning on Phewa Lake: boats, Tal Barahi and mountain reflections',
        excerpt='Head out early, when the water is still and the Annapurna range is most likely to be clear.',
        destination_slug='pokhara',
        place_slug='phewa-lake',
        photos=('pokhara', 'tal-barahi-temple', 'world-peace-pagoda'),
        body="""Phewa Lake is at its calmest early in the morning. On clear days, Machapuchare and the Annapurna range stand above the far shore, and on still water you may see them reflected in the lake.

## On the water
Wooden rowing boats wait along the Lakeside shore, and you can hire one with or without a boatman. A short row takes you to the island temple of Tal Barahi, dedicated to the goddess Barahi.

## Up to the Peace Pagoda
From the southern shore, a path climbs through the forest to the World Peace Pagoda, a white Buddhist stupa with wide views over the lake, the city and, on clear days, the mountains.

## When to go
Autumn (October to November) and spring (March to May) usually bring the clearest mornings. Clouds often hide the peaks in the summer monsoon.

## Good to know
- Wear a life jacket on the boat.
- Clouds often build by late morning, so go early for the best chance of a view.""",
    ),
)

GUIDES_BY_SLUG = {guide.slug: guide for guide in GUIDES}
