"""Scenes and experiences that draw visitors to each destination.

Well-established facts only: what happens, where and roughly when. No prices,
ratings or operator names. Festival dates follow the lunar calendar, so ``when``
gives the usual season and the UI tells travelers to check the year's date.
"""

from dataclasses import dataclass
from typing import Literal

HighlightKind = Literal['views', 'culture', 'festival', 'food', 'walk', 'hike', 'wildlife', 'adventure', 'crafts']


@dataclass(frozen=True)
class Highlight:
    title: str
    kind: HighlightKind
    when: str
    description: str
    place_slug: str = ''


HIGHLIGHTS: dict[str, tuple[Highlight, ...]] = {
    'kathmandu': (
        Highlight(
            'Evening aarti at Pashupatinath', 'culture', 'Every evening at dusk',
            'Priests perform a fire ceremony with lamps, bells and chanting on the banks of the Bagmati. '
            'Visitors watch from the steps across the river.',
            'pashupatinath',
        ),
        Highlight(
            'Walk the kora at Boudhanath', 'culture', 'Early morning and dusk',
            'Join pilgrims walking clockwise around the great stupa, spinning prayer wheels as butter '
            'lamps are lit in the monasteries.',
            'boudhanath',
        ),
        Highlight(
            'Old-city bazaar walk', 'walk', 'Mornings, when the markets are busiest',
            'Walk from Thamel through Asan and Indra Chowk to Durbar Square, past spice stalls, hidden '
            'shrines and courtyards.',
            'asan',
        ),
        Highlight(
            'Newari food in the old city', 'food', 'Any time; snack shops open early',
            'Try bara, choila and a khaja set in the small eateries of the old city.',
        ),
    ),
    'patan': (
        Highlight(
            'Metal and woodcraft workshops', 'crafts', 'Daytime',
            'Patan’s artisans still cast bronze statues and carve wood in workshops around the old city.',
            'golden-temple',
        ),
        Highlight(
            'Rato Machhindranath Jatra', 'festival', 'Spring, usually April to May',
            'A towering chariot is pulled through Patan’s streets over several weeks in one of the '
            'valley’s longest festivals.',
        ),
        Highlight(
            'Durbar Square at sunset', 'views', 'Late afternoon',
            'Sit on the temple steps as the light turns gold on the palace and pagodas.',
            'patan-durbar-square',
        ),
    ),
    'bhaktapur': (
        Highlight(
            'Watch potters at work', 'crafts', 'Daytime, best on dry days',
            'Potters throw clay on hand-turned wheels and set rows of pots to dry in the square.',
            'pottery-square',
        ),
        Highlight(
            'Bisket Jatra', 'festival', 'Nepali New Year, mid-April',
            'Chariots are pulled through the old city in a tug-of-war, and a giant pole is raised to '
            'mark the new year.',
        ),
        Highlight(
            'Juju dhau in a clay pot', 'food', 'Any time',
            'Bhaktapur’s creamy “king of curds” is sold in small clay pots in the old city.',
        ),
    ),
    'kirtipur': (
        Highlight(
            'Valley views from the ridge', 'views', 'Clear mornings, October to March',
            'Kirtipur’s hilltop lanes look out over Kathmandu to the Himalaya on clear days.',
        ),
        Highlight(
            'A Newari meal', 'food', 'Lunch or early evening',
            'Kirtipur is known for Newari food: try a khaja set with choila, bara and beaten rice.',
        ),
    ),
    'nagarkot': (
        Highlight(
            'Sunrise over the Himalaya', 'views', 'Dawn, clearest October to December',
            'On clear mornings the sun lights up a long line of peaks along the northern horizon.',
            'nagarkot-view-tower',
        ),
        Highlight(
            'Hike down to Changu Narayan', 'hike', 'Half a day',
            'A mostly downhill walk through villages and terraced fields to one of the valley’s oldest temples.',
            'changu-narayan',
        ),
    ),
    'dhulikhel': (
        Highlight(
            'Hike to Namo Buddha', 'hike', 'A full day',
            'A trail through farms and villages to the hilltop stupa and monastery at Namo Buddha.',
            'namo-buddha',
        ),
        Highlight(
            'Mountain views at sunrise', 'views', 'Dawn, clearest October to December',
            'Dhulikhel looks out on a wide sweep of Himalayan peaks on clear mornings.',
        ),
        Highlight(
            'Wander old Panauti', 'walk', 'A morning or afternoon',
            'Temples, riverside ghats and brick houses in a quiet Newar town.',
            'panauti',
        ),
    ),
    'pokhara': (
        Highlight(
            'Row across Phewa Lake', 'views', 'Morning, when the water is calm',
            'Hire a wooden boat to the Tal Barahi island temple, with the mountains reflected on clear days.',
            'tal-barahi-temple',
        ),
        Highlight(
            'Sunrise from Sarangkot', 'views', 'Dawn, clearest October to December',
            'The hill above the lake looks straight at Machhapuchhre and the Annapurna range.',
            'sarangkot',
        ),
        Highlight(
            'Paragliding over the lake', 'adventure', 'In good weather',
            'Tandem flights launch from Sarangkot and land by the lake. Fly with a registered operator.',
            'sarangkot',
        ),
        Highlight(
            'Into Gupteshwor Cave', 'adventure', 'Daytime; wettest in the monsoon',
            'Steps lead down past a Shiva shrine to where Davis Falls pours through the rock.',
            'gupteshwor-cave',
        ),
    ),
    'bandipur': (
        Highlight(
            'Evening on the car-free bazaar', 'walk', 'Late afternoon and evening',
            'Stroll the old main street of Newar houses and temples, with tables set out on the stone paving.',
            'bandipur-bazaar',
        ),
        Highlight(
            'Mountain views from Tundikhel', 'views', 'Clear mornings',
            'The open ground at the edge of town looks across the valley to the Himalaya.',
            'tundikhel-viewpoint',
        ),
        Highlight(
            'Explore Siddha Cave', 'adventure', 'Half a day, with a local guide',
            'A steep walk leads down to one of Nepal’s largest caves, full of rock formations.',
            'siddha-cave',
        ),
    ),
    'annapurna-region': (
        Highlight(
            'Sunrise at Poon Hill', 'views', 'Dawn, on the Ghorepani trek',
            'Trekkers climb in the dark to watch the sun rise over Dhaulagiri and Annapurna.',
            'poon-hill',
        ),
        Highlight(
            'Stay in a Gurung village', 'culture', 'On the trek',
            'Stone houses, terraced fields and mountain views in villages such as Ghandruk.',
            'ghandruk',
        ),
    ),
    'everest-region': (
        Highlight(
            'Mani Rimdu at Tengboche', 'festival', 'Usually October or November',
            'Monks perform masked dances in the monastery courtyard, with Ama Dablam behind.',
            'tengboche-monastery',
        ),
        Highlight(
            'Saturday market in Namche', 'culture', 'Saturday mornings',
            'Traders and porters gather in Namche Bazaar for the weekly market.',
            'namche-bazaar',
        ),
        Highlight(
            'Sunrise on Everest from Kala Patthar', 'views', 'Dawn, near Everest Base Camp',
            'The rocky viewpoint gives one of the closest views of Everest’s summit.',
            'kala-patthar',
        ),
    ),
    'chitwan': (
        Highlight(
            'Jeep safari in the national park', 'wildlife', 'Morning or afternoon',
            'Look for one-horned rhinos, deer and many birds. Tigers live here but are rarely seen.',
            'chitwan-national-park',
        ),
        Highlight(
            'Canoe on the Rapti River', 'wildlife', 'Morning',
            'Drift past crocodiles and kingfishers in a dugout canoe, then walk back through the forest '
            'with a guide.',
            'sauraha',
        ),
        Highlight(
            'Tharu stick dance', 'culture', 'Evenings in Sauraha',
            'Tharu dancers perform the traditional stick dance to drums.',
            'tharu-village',
        ),
    ),
    'lumbini': (
        Highlight(
            'Cycle the monastic zone', 'walk', 'Morning or late afternoon',
            'The sacred garden and monasteries are spread out, so many visitors rent a bicycle or rickshaw.',
            'lumbini-monastic-zone',
        ),
        Highlight(
            'Buddha Jayanti', 'festival', 'The full moon of Baisakh, April or May',
            'Pilgrims from many countries gather to celebrate the Buddha’s birth.',
            'maya-devi-temple',
        ),
    ),
    'manang': (
        Highlight(
            'Acclimatisation day in Manang', 'hike', 'A rest day in Manang village',
            'Most trekkers stay a second night and walk up above the village or down to Gangapurna Lake. '
            'Climbing a little and sleeping low helps the body adjust to the altitude.',
            'gangapurna-lake',
        ),
        Highlight(
            'Side trek to Tilicho Lake', 'hike', 'Three to four extra days from Manang',
            'The trail goes through Khangsar and Shree Kharka to lodges at Tilicho Base Camp (about 4,150 m), '
            'then climbs early in the morning to the lake. Part of the way crosses landslide slopes, so go with '
            'a guide and ask locally about conditions.',
            'tilicho-lake',
        ),
        Highlight(
            'Cross the Thorong La', 'adventure', 'Before dawn, usually October to November and March to May',
            'From Thorong Phedi or High Camp, trekkers start in the dark to cross the 5,416 m pass and walk '
            'down to Muktinath. Snow and wind can close it, so check before the crossing.',
            'thorong-la',
        ),
    ),
    'mustang': (
        Highlight(
            'Pilgrimage at Muktinath', 'culture', 'All year; busiest in spring and autumn',
            'Hindu and Buddhist pilgrims bathe under the 108 water spouts and visit the shrine where a '
            'small natural flame burns.',
            'muktinath',
        ),
        Highlight(
            'Tiji festival in Lo Manthang', 'festival', 'Usually May',
            'Three days of masked monastic dances in the walled city, telling the story of a deity '
            'defeating a demon.',
            'lo-manthang',
        ),
        Highlight(
            'Walk the Kali Gandaki valley', 'walk', 'Mornings, before the afternoon wind',
            'Walk between Jomsom, Marpha and Kagbeni through one of the deepest valleys in the world, '
            'past orchards, chortens and old stone villages.',
            'kagbeni',
        ),
    ),
}
