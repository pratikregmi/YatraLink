"""Curated catalog of Nepal destinations and the places inside them.

Content rules: well-established facts only (what a place is, how people usually get
there, commonly recommended seasons). No prices, fees, ratings, visitor counts or
availability - those change and must never be invented. The UI tells travelers to
check current conditions before they go.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Place:
    slug: str
    name: str
    kind: str
    description: str
    aliases: tuple[str, ...] = ()


@dataclass(frozen=True)
class Destination:
    slug: str
    name: str
    region: str
    kind: str
    tagline: str
    summary: str
    best_time: str
    getting_there: str
    tags: tuple[str, ...]
    suggested_services: tuple[str, ...]
    places: tuple[Place, ...] = field(default_factory=tuple)
    aliases: tuple[str, ...] = ()


DESTINATIONS: tuple[Destination, ...] = (
    Destination(
        slug='kathmandu',
        name='Kathmandu',
        region='Kathmandu Valley',
        kind='City',
        tagline="Nepal's capital, temples and old bazaars",
        summary=(
            "Nepal's capital and the usual starting point for a trip. The old city is full of "
            'temples, courtyards and markets, and several of its monuments are part of the '
            'Kathmandu Valley UNESCO World Heritage Site.'
        ),
        best_time='October to November and March to May are popular for clear skies.',
        getting_there='Tribhuvan International Airport in Kathmandu is the main international gateway.',
        tags=('culture', 'heritage', 'temples', 'food', 'shopping', 'city'),
        suggested_services=('guide', 'driver'),
        aliases=('ktm', 'kathmandu valley'),
        places=(
            Place(
                'kathmandu-durbar-square', 'Kathmandu Durbar Square', 'Heritage site',
                'The old royal palace square, also called Basantapur Durbar Square, with palaces, '
                'temples and the Kumari Ghar, home of the living goddess.',
                aliases=('basantapur', 'hanuman dhoka', 'kumari'),
            ),
            Place(
                'swayambhunath', 'Swayambhunath', 'Buddhist stupa',
                'A hilltop stupa overlooking the city, known to many visitors as the Monkey Temple.',
                aliases=('monkey temple', 'swayambhu'),
            ),
            Place(
                'boudhanath', 'Boudhanath Stupa', 'Buddhist stupa',
                'One of the largest stupas in Nepal and a centre of Tibetan Buddhist life, '
                'circled by monasteries and cafes.',
                aliases=('boudha', 'bouddha', 'boudha stupa'),
            ),
            Place(
                'pashupatinath', 'Pashupatinath Temple', 'Hindu temple',
                'A major Hindu temple complex on the Bagmati River. Only Hindus may enter the main '
                'temple; visitors can view the complex from the riverbank.',
                aliases=('pashupati',),
            ),
            Place(
                'thamel', 'Thamel', 'Neighbourhood',
                'The busy traveler district for guesthouses, trekking gear, restaurants and nightlife.',
            ),
            Place(
                'garden-of-dreams', 'Garden of Dreams', 'Garden',
                'A restored neo-classical garden near Thamel, a quiet break from the streets.',
            ),
            Place(
                'asan', 'Asan Bazaar', 'Market',
                'One of the oldest market squares in the city, where six lanes meet around the '
                'Annapurna Ajima temple. Spices, grains, fabrics and household goods are sold here.',
                aliases=('asan tole', 'asan market', 'annapurna ajima'),
            ),
            Place(
                'indra-chowk', 'Indra Chowk', 'Market',
                'A busy old-city square between Asan and Durbar Square, known for its shawl and bead '
                'sellers and the Akash Bhairav temple.',
                aliases=('indrachowk', 'bead market'),
            ),
            Place(
                'narayanhiti-palace-museum', 'Narayanhiti Palace Museum', 'Museum',
                'The former royal palace, opened as a museum after Nepal became a republic in 2008.',
                aliases=('narayanhiti', 'royal palace'),
            ),
            Place(
                'kopan-monastery', 'Kopan Monastery', 'Buddhist monastery',
                'A Tibetan Buddhist monastery on a hill north of Boudhanath, known for its meditation '
                'courses for visitors.',
                aliases=('kopan',),
            ),
        ),
    ),
    Destination(
        slug='patan',
        name='Patan (Lalitpur)',
        region='Kathmandu Valley',
        kind='Historic city',
        tagline='Newar art, metalwork and a royal square',
        summary=(
            "Patan, also called Lalitpur, sits just south of Kathmandu across the Bagmati River. "
            'It is known for Newar architecture, metal and wood craftsmanship, and one of the '
            "valley's finest Durbar Squares."
        ),
        best_time='October to November and March to May are popular for clear skies.',
        getting_there='Across the Bagmati River from Kathmandu; a short taxi or bus ride.',
        tags=('culture', 'heritage', 'art', 'architecture', 'museums', 'crafts'),
        suggested_services=('guide',),
        aliases=('lalitpur', 'yala'),
        places=(
            Place(
                'patan-durbar-square', 'Patan Durbar Square', 'Heritage site',
                'A square of palaces and temples that is part of the Kathmandu Valley World Heritage Site.',
                aliases=('patan square', 'lalitpur durbar square', 'patan durbar'),
            ),
            Place(
                'patan-museum', 'Patan Museum', 'Museum',
                'Housed in part of the old palace, with a well-presented collection of sacred art.',
            ),
            Place(
                'krishna-mandir', 'Krishna Mandir', 'Hindu temple',
                'A 17th-century stone temple in Patan Durbar Square, built in the shikhara style.',
                aliases=('krishna temple',),
            ),
            Place(
                'golden-temple', 'Golden Temple (Hiranya Varna Mahavihar)', 'Buddhist monastery',
                'A Buddhist monastery courtyard with gilded roofs and detailed metalwork.',
                aliases=('hiranya varna mahavihar', 'kwa bahal'),
            ),
            Place(
                'kumbheshwar-temple', 'Kumbheshwar Temple', 'Hindu temple',
                'A five-tiered pagoda dedicated to Shiva, one of only a few five-roofed temples in the valley.',
                aliases=('kumbheshwar',),
            ),
            Place(
                'mahabouddha-temple', 'Mahabouddha Temple', 'Buddhist temple',
                'A terracotta temple tucked into a courtyard, covered in thousands of small Buddha images.',
                aliases=('mahabuddha', 'temple of a thousand buddhas'),
            ),
        ),
    ),
    Destination(
        slug='bhaktapur',
        name='Bhaktapur',
        region='Kathmandu Valley',
        kind='Historic city',
        tagline='Medieval squares, pottery and pagodas',
        summary=(
            'A well-preserved medieval Newar city east of Kathmandu, with brick lanes, pottery '
            'workshops and temple squares. Visitors pay an entry fee to the old city.'
        ),
        best_time='October to November and March to May are popular for clear skies.',
        getting_there='About 13 km east of Kathmandu by road.',
        tags=('culture', 'heritage', 'architecture', 'crafts', 'food'),
        suggested_services=('guide', 'driver'),
        aliases=('bhadgaon', 'khwopa'),
        places=(
            Place(
                'bhaktapur-durbar-square', 'Bhaktapur Durbar Square', 'Heritage site',
                'The royal square with the 55-Window Palace and the Golden Gate.',
                aliases=('bhaktapur square', '55 window palace', 'golden gate'),
            ),
            Place(
                'nyatapola-temple', 'Nyatapola Temple', 'Hindu temple',
                "A five-storey pagoda in Taumadhi Square, one of the tallest temples in the valley.",
                aliases=('taumadhi', 'nyatapola'),
            ),
            Place(
                'pottery-square', 'Pottery Square', 'Craft area',
                'Where potters shape and dry clay pots in the open air.',
            ),
            Place(
                'dattatreya-square', 'Dattatreya Square', 'Heritage site',
                'An older square known for its temple and traditional woodcarving.',
                aliases=('peacock window',),
            ),
            Place(
                'siddha-pokhari', 'Siddha Pokhari', 'Pond',
                'A large old pond near the western entrance to the city, a calm spot at sunset.',
                aliases=('siddha pond',),
            ),
        ),
    ),
    Destination(
        slug='nagarkot',
        name='Nagarkot',
        region='Kathmandu Valley rim',
        kind='Hill station',
        tagline='Himalayan sunrise views near the valley',
        summary=(
            'A hill village on the eastern rim of the Kathmandu Valley, visited for sunrise views '
            'of the Himalaya on clear days and for easy day hikes.'
        ),
        best_time='October to December usually gives the clearest mountain views.',
        getting_there='About 1 to 1.5 hours by road east of Kathmandu.',
        tags=('mountains', 'sunrise', 'hiking', 'nature', 'views'),
        suggested_services=('guide', 'driver'),
        places=(
            Place(
                'nagarkot-view-tower', 'Nagarkot viewpoint', 'Viewpoint',
                'The ridge-top viewpoint where visitors gather for sunrise over the mountains.',
                aliases=('nagarkot sunrise',),
            ),
            Place(
                'changu-narayan', 'Changu Narayan Temple', 'Hindu temple',
                'An ancient hilltop temple, part of the Kathmandu Valley World Heritage Site, '
                'often reached on a hike from Nagarkot.',
                aliases=('changunarayan',),
            ),
        ),
    ),
    Destination(
        slug='pokhara',
        name='Pokhara',
        region='Gandaki Province',
        kind='Lakeside city',
        tagline='Lakes, mountain views and adventure',
        summary=(
            "A relaxed lakeside city with views of the Annapurna range on clear days. It is the "
            'gateway to Annapurna treks and a base for paragliding, boating and hiking.'
        ),
        best_time='October to November and March to May are popular; summer is the monsoon season.',
        getting_there='A short flight or roughly 6 to 8 hours by road from Kathmandu.',
        tags=('lakes', 'mountains', 'adventure', 'paragliding', 'nature', 'relaxing'),
        suggested_services=('guide', 'trekking_guide', 'driver'),
        places=(
            Place(
                'phewa-lake', 'Phewa Lake', 'Lake',
                'The lake at the heart of Lakeside, with boats out to the Tal Barahi temple island.',
                aliases=('fewa lake', 'lakeside'),
            ),
            Place(
                'sarangkot', 'Sarangkot', 'Viewpoint',
                'A hilltop above the lake known for sunrise mountain views and paragliding launches.',
                aliases=('paragliding',),
            ),
            Place(
                'world-peace-pagoda', 'World Peace Pagoda', 'Buddhist stupa',
                'A white stupa on a ridge above Phewa Lake with views over the city.',
                aliases=('shanti stupa', 'peace pagoda'),
            ),
            Place(
                'davis-falls', "Davis Falls", 'Waterfall',
                'A waterfall that disappears into a narrow gorge, near the Gupteshwor cave.',
                aliases=('devis falls', 'patale chango'),
            ),
            Place(
                'tal-barahi-temple', 'Tal Barahi Temple', 'Hindu temple',
                'A small two-tiered temple on an island in Phewa Lake, reached by rowing boat.',
                aliases=('barahi temple', 'tal barahi', 'lake temple'),
            ),
            Place(
                'gupteshwor-cave', 'Gupteshwor Mahadev Cave', 'Cave',
                'A cave across the road from Davis Falls with a Shiva shrine. Steps lead down to where '
                'the falls pour through the rock.',
                aliases=('gupteshwor', 'gupteshwar cave'),
            ),
            Place(
                'bindhyabasini-temple', 'Bindhyabasini Temple', 'Hindu temple',
                'A hilltop temple in the old part of Pokhara, busy with worshippers in the morning.',
                aliases=('bindhyabasini', 'bindabasini'),
            ),
            Place(
                'international-mountain-museum', 'International Mountain Museum', 'Museum',
                'A museum about the Himalaya: mountaineering history, the people who live in the '
                'mountains, and their geology and wildlife.',
                aliases=('mountain museum',),
            ),
            Place(
                'begnas-lake', 'Begnas Lake', 'Lake',
                'A quieter lake east of the city, surrounded by farms and forest, with boats for hire.',
                aliases=('begnas',),
            ),
        ),
    ),
    Destination(
        slug='annapurna-region',
        name='Annapurna Region',
        region='Gandaki Province',
        kind='Trekking region',
        tagline='Classic Himalayan treks from Pokhara',
        summary=(
            "One of Nepal's most popular trekking areas, with routes from short hikes to multi-week "
            'circuits through villages, forests and high mountain passes. Trekking permits are required.'
        ),
        best_time='October to November and March to May are the main trekking seasons.',
        getting_there='Most treks start from Pokhara with a drive to the trailhead.',
        tags=('trekking', 'mountains', 'hiking', 'villages', 'adventure'),
        suggested_services=('trekking_guide', 'porter', 'sherpa'),
        aliases=('annapurna', 'acap'),
        places=(
            Place(
                'poon-hill', 'Poon Hill', 'Trek',
                'A shorter trek via Ghorepani to a famous sunrise viewpoint over Annapurna and Dhaulagiri.',
                aliases=('ghorepani', 'ghorepani poon hill'),
            ),
            Place(
                'annapurna-base-camp', 'Annapurna Base Camp', 'Trek',
                'A trek into the Annapurna Sanctuary, a ring of high peaks.',
                aliases=('abc', 'annapurna sanctuary'),
            ),
            Place(
                'ghandruk', 'Ghandruk', 'Village',
                'A Gurung village with stone houses and mountain views, reachable on a short trek.',
            ),
            Place(
                'annapurna-circuit', 'Annapurna Circuit', 'Trek',
                'A long trek around the Annapurna massif, crossing the Thorong La pass.',
                aliases=('thorong la',),
            ),
        ),
    ),
    Destination(
        slug='everest-region',
        name='Everest Region (Khumbu)',
        region='Koshi Province',
        kind='Trekking region',
        tagline='Sherpa villages and the road to Everest',
        summary=(
            'The Khumbu valley in Sagarmatha National Park, a UNESCO World Heritage Site and home '
            'to Mount Everest and Sherpa communities. Treks here reach high altitude, so '
            'acclimatisation days matter.'
        ),
        best_time='October to November and March to May are the main trekking seasons.',
        getting_there='Most treks begin with a flight to Lukla, then continue on foot.',
        tags=('trekking', 'mountains', 'high altitude', 'sherpa culture', 'adventure'),
        suggested_services=('trekking_guide', 'sherpa', 'porter'),
        aliases=('everest', 'khumbu', 'sagarmatha', 'ebc'),
        places=(
            Place(
                'everest-base-camp', 'Everest Base Camp', 'Trek',
                'The classic multi-day trek through Sherpa villages to the foot of Everest.',
                aliases=('ebc', 'everest base camp trek'),
            ),
            Place(
                'namche-bazaar', 'Namche Bazaar', 'Village',
                'The main Sherpa town and acclimatisation stop on the way to Everest.',
                aliases=('namche',),
            ),
            Place(
                'tengboche-monastery', 'Tengboche Monastery', 'Buddhist monastery',
                'A monastery on a ridge facing Ama Dablam and Everest.',
                aliases=('tengboche', 'thyangboche'),
            ),
            Place(
                'kala-patthar', 'Kala Patthar', 'Viewpoint',
                'A viewpoint above Gorak Shep known for close views of Everest.',
                aliases=('kalapatthar',),
            ),
        ),
    ),
    Destination(
        slug='chitwan',
        name='Chitwan',
        region='Bagmati Province (Terai)',
        kind='National park',
        tagline='Jungle safaris and wildlife in the lowlands',
        summary=(
            'Chitwan National Park, a UNESCO World Heritage Site in the southern lowlands, protects '
            'forest and grassland home to one-horned rhinoceros and Bengal tigers. Sauraha is the '
            'main base for visitors.'
        ),
        best_time='October to March is cooler and popular for wildlife viewing.',
        getting_there='Several hours by road from Kathmandu or Pokhara, or fly to Bharatpur.',
        tags=('wildlife', 'nature', 'safari', 'jungle', 'tharu culture'),
        suggested_services=('guide', 'driver'),
        aliases=('chitwan national park', 'sauraha'),
        places=(
            Place(
                'chitwan-national-park', 'Chitwan National Park', 'National park',
                'Guided jeep, canoe and walking safaris through forest and grassland.',
                aliases=('jungle safari', 'safari', 'rhino'),
            ),
            Place(
                'sauraha', 'Sauraha', 'Village',
                'The riverside village most visitors stay in, close to the park entrance.',
            ),
            Place(
                'tharu-village', 'Tharu villages', 'Culture',
                'Communities of the Tharu people, known for their traditional houses and dances.',
                aliases=('tharu culture', 'tharu dance'),
            ),
        ),
    ),
    Destination(
        slug='lumbini',
        name='Lumbini',
        region='Lumbini Province',
        kind='Pilgrimage site',
        tagline='Birthplace of the Buddha',
        summary=(
            'The birthplace of Siddhartha Gautama, the Buddha, and a UNESCO World Heritage Site. '
            'The sacred garden and a zone of monasteries built by many countries draw pilgrims '
            'and visitors from around the world.'
        ),
        best_time='October to March is cooler; summers in the lowlands are hot.',
        getting_there='Fly to Bhairahawa (Gautam Buddha International Airport), then a short drive.',
        tags=('spiritual', 'buddhism', 'heritage', 'pilgrimage', 'culture'),
        suggested_services=('guide', 'driver'),
        aliases=('birthplace of buddha', 'buddha birthplace'),
        places=(
            Place(
                'maya-devi-temple', 'Maya Devi Temple', 'Sacred site',
                'The temple marking the traditional birth spot of the Buddha, inside the sacred garden.',
                aliases=('mayadevi', 'sacred garden'),
            ),
            Place(
                'ashoka-pillar', 'Ashoka Pillar', 'Monument',
                'A stone pillar erected by Emperor Ashoka, with an inscription about the birthplace.',
                aliases=('ashokan pillar',),
            ),
            Place(
                'lumbini-monastic-zone', 'Monastic Zone', 'Monasteries',
                'Monasteries built in the styles of different Buddhist countries.',
                aliases=('monasteries',),
            ),
        ),
    ),
    Destination(
        slug='kirtipur',
        name='Kirtipur',
        region='Kathmandu Valley',
        kind='Historic town',
        tagline='A Newar hill town above the valley',
        summary=(
            'A Newar town on a ridge south-west of Kathmandu, with old temples, quiet lanes and '
            'views across the valley. It is known for Newari food and is home to Tribhuvan University.'
        ),
        best_time='October to November and March to May are popular for clear skies.',
        getting_there='About 5 km south-west of central Kathmandu by road.',
        tags=('culture', 'heritage', 'food', 'newari', 'views'),
        suggested_services=('guide',),
        aliases=('kipu',),
        places=(
            Place(
                'bagh-bhairab-temple', 'Bagh Bhairab Temple', 'Hindu temple',
                'A three-tiered temple to Bhairab in the form of a tiger, its walls hung with old '
                'swords and shields.',
                aliases=('bagh bhairav', 'tiger temple'),
            ),
        ),
    ),
    Destination(
        slug='dhulikhel',
        name='Dhulikhel and Panauti',
        region='Kavrepalanchok',
        kind='Hill town',
        tagline='Mountain views and old Newar towns east of the valley',
        summary=(
            'Dhulikhel is a Newar hill town on the Araniko Highway with wide Himalayan views on clear '
            'days. Nearby are the Buddhist pilgrimage site of Namo Buddha and the old town of Panauti.'
        ),
        best_time='October to December usually gives the clearest mountain views.',
        getting_there='About 30 km east of Kathmandu by road.',
        tags=('mountains', 'views', 'hiking', 'culture', 'newari', 'villages'),
        suggested_services=('guide', 'driver'),
        places=(
            Place(
                'namo-buddha', 'Namo Buddha', 'Buddhist stupa',
                'A hilltop pilgrimage site with a stupa and a large Tibetan Buddhist monastery, often '
                'reached on a day hike from Dhulikhel.',
                aliases=('namobuddha',),
            ),
            Place(
                'panauti', 'Panauti', 'Historic town',
                'An old Newar town where two rivers meet, with temples and traditional brick houses.',
                aliases=('indreshwar',),
            ),
        ),
    ),
    Destination(
        slug='bandipur',
        name='Bandipur',
        region='Gandaki Province',
        kind='Hill town',
        tagline='A car-free Newar bazaar on a ridge',
        summary=(
            'A Newar trading town on a ridge above the Kathmandu to Pokhara highway. Its main street of '
            'old houses is closed to cars, and on clear days the Himalaya line the horizon.'
        ),
        best_time='October to November and March to May are popular for clear skies.',
        getting_there='A short drive up from Dumre on the Kathmandu to Pokhara highway.',
        tags=('culture', 'heritage', 'views', 'hiking', 'newari', 'relaxing'),
        suggested_services=('guide', 'driver'),
        places=(
            Place(
                'bandipur-bazaar', 'Bandipur Bazaar', 'Old town',
                'The car-free main street of three-storey Newar houses, temples and small shops.',
                aliases=('bandipur bazar', 'old bazaar'),
            ),
            Place(
                'tundikhel-viewpoint', 'Tundikhel', 'Viewpoint',
                'An open ground at the edge of town with views over the valley and to the mountains.',
                aliases=('tudikhel',),
            ),
            Place(
                'siddha-cave', 'Siddha Cave', 'Cave',
                'One of the largest caves in Nepal, reached by a steep walk down from Bandipur.',
                aliases=('siddha gufa',),
            ),
        ),
    ),
    Destination(
        slug='manang',
        name='Manang',
        region='Gandaki Province',
        kind='Trekking region',
        tagline='High valley of the Annapurna Circuit, Tilicho Lake and Thorong La',
        summary=(
            'A high, dry valley on the north side of the Annapurna range, on the Annapurna Circuit. '
            'Manang village, at about 3,500 m, is where trekkers rest to acclimatise before the side '
            'trek to Tilicho Lake or the climb over the Thorong La pass to Muktinath. The valley is '
            'inside the Annapurna Conservation Area, so a permit is required.'
        ),
        best_time=(
            'October to November and March to May. Snow can close Tilicho Lake and the Thorong La at '
            'any time of year, so check before you go.'
        ),
        getting_there=(
            'A rough road runs up the Marsyangdi valley from Besisahar through Chame to Manang, served by '
            'jeeps. Many trekkers walk all or part of the way.'
        ),
        tags=('trekking', 'mountains', 'lakes', 'high altitude', 'villages', 'buddhist', 'adventure'),
        suggested_services=('trekking_guide', 'porter'),
        aliases=('manang valley', 'tilicho', 'thorong la', 'thorung la', 'nar phu'),
        places=(
            Place(
                'manang-village', 'Manang village', 'Village',
                'The main village of the upper valley: stone houses, prayer walls, lodges and bakeries. '
                'Most trekkers spend an extra day here to adjust to the altitude.',
                aliases=('manang',),
            ),
            Place(
                'gangapurna-lake', 'Gangapurna Lake', 'Lake',
                'A glacial lake just below Manang village, fed by glaciers from Gangapurna and '
                'Annapurna III. A short walk on an acclimatisation day.',
                aliases=('gangapurna',),
            ),
            Place(
                'tilicho-lake', 'Tilicho Lake', 'Lake',
                'A glacial lake at about 4,919 m below Tilicho Peak. It is a side trek of three to four '
                'days from Manang, via Khangsar and the lodges at Tilicho Base Camp.',
                aliases=('tilicho', 'tilicho tal', 'tilicho base camp'),
            ),
            Place(
                'khangsar', 'Khangsar', 'Village',
                'An old stone village at about 3,750 m on the trail from Manang to Tilicho Base Camp.',
                aliases=('khangsar village',),
            ),
            Place(
                'pisang', 'Pisang', 'Village',
                'Upper and Lower Pisang face Annapurna II across the valley, a day below Manang.',
                aliases=('upper pisang', 'lower pisang'),
            ),
            Place(
                'thorong-la', 'Thorong La', 'Mountain pass',
                'The 5,416 m pass that joins Manang to Muktinath in Mustang. Trekkers set off before dawn '
                'from Thorong Phedi or High Camp.',
                aliases=('thorung la', 'thorong la pass', 'thorong phedi', 'high camp'),
            ),
        ),
    ),
    Destination(
        slug='mustang',
        name='Mustang',
        region='Gandaki Province',
        kind='Trekking region',
        tagline='Desert valleys, Muktinath and the walled city of Lo Manthang',
        summary=(
            'A high, dry district north of the Annapurna and Dhaulagiri ranges, along the Kali Gandaki '
            'valley. Lower Mustang (Jomsom, Marpha, Kagbeni and Muktinath) is reached by road or a short '
            'flight. Upper Mustang, the old Kingdom of Lo around Lo Manthang, was closed to outsiders '
            'until 1992 and needs a special restricted-area permit.'
        ),
        best_time=(
            'March to November. Mustang lies in the rain shadow of the Himalaya, so it stays fairly dry '
            'during the monsoon; winters are very cold.'
        ),
        getting_there=(
            'Short flights from Pokhara to Jomsom, or a long drive up the Kali Gandaki valley road from '
            'Pokhara. Trekkers on the Annapurna Circuit arrive over the Thorong La from Manang.'
        ),
        tags=('trekking', 'mountains', 'culture', 'buddhist', 'pilgrimage', 'heritage', 'desert'),
        suggested_services=('trekking_guide', 'driver', 'porter'),
        aliases=('upper mustang', 'lower mustang', 'kingdom of lo', 'jomsom', 'muktinath', 'lo manthang'),
        places=(
            Place(
                'jomsom', 'Jomsom', 'Town',
                'The district headquarters on the Kali Gandaki, with an airport and roads to Muktinath '
                'and Upper Mustang.',
                aliases=('jomsom airport',),
            ),
            Place(
                'marpha', 'Marpha', 'Village',
                'A whitewashed Thakali village with narrow stone lanes, known for its apple orchards.',
                aliases=('marpha village',),
            ),
            Place(
                'kagbeni', 'Kagbeni', 'Village',
                'An old village where the Jhong river meets the Kali Gandaki, the gateway to Upper Mustang.',
            ),
            Place(
                'muktinath', 'Muktinath Temple', 'Temple',
                'A temple complex sacred to both Hindus and Buddhists, below the Thorong La. Trekkers '
                'crossing the pass from Manang come down here.',
                aliases=('muktinath temple', 'ranipauwa', 'chumig gyatsa'),
            ),
            Place(
                'lo-manthang', 'Lo Manthang', 'Walled city',
                'The walled capital of the old Kingdom of Lo in Upper Mustang, with centuries-old '
                'monasteries and a royal palace. A restricted-area permit is needed.',
                aliases=('lomanthang', 'lo mantang'),
            ),
        ),
    ),
)

DESTINATIONS_BY_SLUG: dict[str, Destination] = {destination.slug: destination for destination in DESTINATIONS}

# Languages travelers commonly search for. Guides pick from this list so filters match exactly.
SUPPORTED_LANGUAGES: tuple[str, ...] = (
    'English', 'Nepali', 'Hindi', 'Chinese', 'Japanese', 'Korean', 'Russian', 'French',
    'German', 'Spanish', 'Italian', 'Portuguese', 'Dutch', 'Polish', 'Hebrew', 'Arabic',
    'Thai', 'Tibetan', 'Newari', 'Bengali',
)
SUPPORTED_LANGUAGE_KEYS: dict[str, str] = {language.lower(): language for language in SUPPORTED_LANGUAGES}


def _normalize(text: str) -> str:
    return ' '.join(text.lower().replace('-', ' ').split())


def search_destinations(query: str | None) -> list[tuple[Destination, list[Place]]]:
    """Return destinations matching the query, best match first, with the places that matched."""
    if not query or not query.strip():
        return [(destination, []) for destination in DESTINATIONS]

    needle = _normalize(query)
    words = needle.split()
    results: list[tuple[int, int, Destination, list[Place]]] = []
    for order, destination in enumerate(DESTINATIONS):
        names = [_normalize(destination.name), *(_normalize(alias) for alias in destination.aliases)]
        score = 0
        if any(name == needle for name in names):
            score = 100
        elif any(needle in name for name in names):
            score = 80
        elif needle in _normalize(destination.region):
            score = 40

        matched_places = []
        for place in destination.places:
            place_names = [_normalize(place.name), *(_normalize(alias) for alias in place.aliases)]
            if any(needle in name for name in place_names) or all(
                any(word in name for name in place_names) for word in words
            ):
                matched_places.append(place)
        if matched_places:
            score = max(score, 90 if any(_normalize(p.name) == needle for p in matched_places) else 70)

        if not score and any(needle in tag or tag in needle for tag in destination.tags):
            score = 30
        if not score and all(
            any(word in field_text for field_text in (*names, _normalize(destination.summary), *destination.tags))
            for word in words
        ):
            score = 20

        if score:
            results.append((-score, order, destination, matched_places))

    results.sort(key=lambda item: (item[0], item[1]))
    return [(destination, places) for _, _, destination, places in results]
