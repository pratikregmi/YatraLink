"""Nepal's communities and their traditional dress, festivals and arts.

Content rules:
- Only facts from the sources listed on each entry. No population counts, ratings or claims
  that a community lives "only" in one place: these are the areas where many live.
- Traditional dress is described as it is worn today: mostly at festivals, weddings and
  cultural events, while everyday clothing is usually modern.
- ``photo`` is a key into the frontend's credited photo set, or empty when there is none.
"""

from dataclasses import dataclass, field

WIKI = 'https://en.wikipedia.org/wiki/'
COSTUMES = ('Onlinekhabar: Know 6 major ethnic costumes of Nepal', 'https://english.onlinekhabar.com/major-ethnic-costumes-of-nepal.html')


@dataclass(frozen=True)
class Garment:
    name: str
    description: str


@dataclass(frozen=True)
class Festival:
    name: str
    when: str
    description: str


ZONE_LABELS: dict[str, str] = {
    'mountains': 'Mountains',
    'hills': 'Hills',
    'valley': 'Kathmandu Valley',
    'plains': 'Terai plains',
}


@dataclass(frozen=True)
class Community:
    slug: str
    zone: str
    name: str
    self_name: str
    tagline: str
    intro: str
    homeland: str
    language: str
    women: tuple[Garment, ...]
    men: tuple[Garment, ...]
    festivals: tuple[Festival, ...]
    arts: tuple[str, ...]
    sources: tuple[tuple[str, str], ...]
    ornaments: str = ''
    destinations: tuple[str, ...] = ()
    meet_note: str = ''
    food_category: str = ''
    photo: str = ''
    # More credited photos for the community page, in display order.
    gallery: tuple[str, ...] = field(default=())


WORN_TODAY = (
    'Most people wear everyday modern clothes. Traditional dress comes out for festivals, weddings, '
    'rituals and cultural programmes, where it is worn with pride.'
)

COMMUNITIES: tuple[Community, ...] = (
    Community(
        slug='newar',
        zone='valley',
        name='Newar',
        self_name='Newa',
        tagline='Builders of the Kathmandu Valley’s old towns',
        intro=(
            'The Newars are the people behind the temples, courtyards and festivals of the Kathmandu '
            'Valley. They share the Nepal Bhasa language and follow Newar Hinduism and Buddhism, often both.'
        ),
        homeland='Kathmandu Valley and the old trading towns around it.',
        language='Nepal Bhasa (Newari)',
        women=(
            Garment('Haku patasi', 'A black cotton sari with a red border, the best-known dress of Jyapu (farming) Newar women.'),
            Garment('Patuka and shawl', 'A white cotton waistband, with a shawl worn diagonally over the blouse.'),
            Garment('Kapa lakaan', 'Shoes of red cloth decorated with glitter and colourful beads.'),
        ),
        men=(
            Garment('Tapalan and suruwa', 'A long, double-breasted shirt (usually knee length) with fitted trousers.'),
            Garment('Topi and waistcoat', 'A cap and a black waistcoat, worn with a white patuka.'),
        ),
        ornaments='Bracelets (chura) and necklaces (mala) are a big part of the outfit.',
        festivals=(
            Festival('Yenya (Indra Jatra)', 'Late summer', 'Kathmandu’s biggest street festival, when the chariots of the living goddess Kumari and two child gods are pulled through the old city.'),
            Festival('Mha Puja', 'During Tihar, in autumn', 'Newars mark Nepal Sambat New Year by worshipping their own body for a strong year ahead.'),
            Festival('Sa Paru (Gai Jatra)', 'Late summer', 'Families who lost someone in the past year join a parade, often with children dressed as cows or saints.'),
        ),
        arts=('Masked dances and dance dramas (Daboo Pyakhan)', 'Dhime drum dance', 'Jatras: chariot and shrine processions'),
        destinations=('kathmandu', 'patan', 'bhaktapur', 'kirtipur', 'dhulikhel', 'bandipur'),
        meet_note='Festival days in the old squares of Kathmandu, Patan and Bhaktapur are the best time to see haku patasi worn.',
        food_category='newari',
        sources=(('Wikipedia: Newar people', WIKI + 'Newar_people'), COSTUMES),
        photo='culture-newar',
        gallery=('culture-newar-2', 'culture-newar-3'),
    ),
    Community(
        slug='gurung',
        zone='hills',
        name='Gurung',
        self_name='Tamu',
        tagline='Hill villages below the Annapurnas',
        intro=(
            'Gurungs call themselves Tamu. They have lived for centuries in the hills of Gandaki Province, '
            'herding sheep and farming, and are famous worldwide as Gurkha soldiers.'
        ),
        homeland='Hills and mountains of Gandaki Province, including Kaski, Lamjung, Parbat and Manang.',
        language='Gurung (Tamu Kyi)',
        women=(
            Garment('Chaubandi cholo', 'A blouse that ties across the front.'),
            Garment('Phariya or lungi', 'A wrap-around skirt.'),
            Garment('Ghalek and patuki', 'A cloth worn across the body from the shoulder to the waist, tied with a patuki sash.'),
            Garment('Pachhyauri', 'A head and shoulder cloth.'),
        ),
        men=(
            Garment('Kachhad', 'A white wrap-around lower garment.'),
            Garment('Bhoto', 'A short-sleeved shirt tied at the front.'),
            Garment('Bhangra', 'A handwoven wrap, traditionally of nettle fibre, crossed over the chest and used as a carrying pouch.'),
        ),
        ornaments='Dori in the hair, kantha and muga ko mala bead necklaces, earrings, nose rings, anklets and bangles.',
        festivals=(
            Festival('Tamu Lhosar', '15 Poush (around 30 December)', 'The Gurung New Year, with dances, music and a sea of traditional dress.'),
        ),
        arts=('Ghyabri and Pachyu priests, who keep older Bon and shamanic traditions alive', 'Lama-led Buddhist rituals at Lhosar and family ceremonies'),
        destinations=('pokhara', 'annapurna-region'),
        meet_note='Pokhara’s Tamu Lhosar celebrations and Gurung hill villages on the Annapurna trails.',
        sources=(('Wikipedia: Gurung people', WIKI + 'Gurung_people'),),
        photo='culture-gurung',
        gallery=('culture-gurung-2', 'culture-gurung-3'),
    ),
    Community(
        slug='magar',
        zone='hills',
        name='Magar',
        self_name='Magar',
        tagline='One of Nepal’s largest Indigenous peoples',
        intro=(
            'Magars are a Tibeto-Burman people of Nepal’s western and central hills, and one of the main '
            'communities of the Gurkha regiments. Their dress is close to the Gurung style, with its own ornaments.'
        ),
        homeland='Western and central hills, including Palpa, Gulmi, Myagdi, Rolpa, Rukum, Tanahun and Baglung.',
        language='Magar languages',
        women=(
            Garment('Phariya or lungi', 'A wrap skirt, usually in a dark colour.'),
            Garment('Chaubandi cholo', 'A closed blouse, worn with a heavy patuka waistband in bright yellow or blue.'),
            Garment('Majetro', 'A shawl-like cloth worn on the head, with a ghalek tied at the shoulder.'),
        ),
        men=(
            Garment('Kachhad', 'A knee-length wrap.'),
            Garment('Bhoto and topi', 'A vest tied at the shoulders and the Nepali topi, with a shawl wrapped diagonally across both shoulders.'),
        ),
        ornaments=(
            'Madwari on the ears, bulaki and phuli on the nose, a silver coin necklace (haari), pote beads '
            'with a gold tilhari, and sirbandi and sirphuli on the head.'
        ),
        festivals=(
            Festival('Maghe Sankranti', '1 Magh (mid-January)', 'One of the most important Magar festivals and a national festival of the Magar community, marking the start of ubheli, the “up” half of the year.'),
        ),
        arts=('Sorathi and Maruni dances, danced at Tihar', 'Ghatu, Jhorra and Sunimaya folk songs and dances'),
        sources=(('Wikipedia: Magars', WIKI + 'Magars'), COSTUMES),
        photo='culture-magar',
        gallery=('culture-magar-2',),
    ),
    Community(
        slug='tharu',
        zone='plains',
        name='Tharu',
        self_name='Tharu',
        tagline='People of the Terai plains and forests',
        intro=(
            'The Tharu are the Indigenous people of the Terai, Nepal’s southern plains. Each Tharu group, '
            'from Chitwan to the far west, has its own dialect, dress and customs.'
        ),
        homeland='The Terai, from Kanchanpur and Kailali in the far west through Dang, Bardiya and Chitwan to the eastern plains.',
        language='Tharu languages, which differ by region',
        women=(
            Garment('Cholia', 'A blouse, usually black.'),
            Garment('Nahagi and uporona', 'A white knee-length wrap with a cloth wrapped around the chest.'),
            Garment('Lehenga and choli (Rana Tharu)', 'Colourful skirts and blouses of the far west, which can use about 16 metres of cloth for one outfit.'),
        ),
        men=(
            Garment('Mardani', 'A dhoti, worn with an inner garment called phad.'),
        ),
        ornaments='Heavy silver jewellery; among Rana Tharu women a full set can weigh four to five kilograms.',
        festivals=(
            Festival('Maghi', '1 Magh (mid-January)', 'Maghe Sankranti, a national festival of the Tharu community, called Maghi, Tila Sankranti, Kichhra or Khichdi depending on the place.'),
            Festival('Ashtimki', 'Krishna Janmashtami (late summer)', 'In the west, a painting about the creation of the world is made on the wall of the village elder’s house.'),
            Festival('Jitiya', 'Autumn', 'Women of central and eastern Nepal fast for the wellbeing of their children.'),
        ),
        arts=(
            'Lathi naach (stick dance), performed at Dashain',
            'Sakhiya dance',
            'Painted mud walls and decorated clay grain stores (bhakari)',
            'Sikki grass baskets',
        ),
        destinations=('chitwan', 'lumbini'),
        meet_note='Tharu villages around Chitwan, where local groups perform the stick dance.',
        food_category='tharu',
        sources=(('Wikipedia: Tharu people', WIKI + 'Tharu_people'), COSTUMES, ('Ratopati: Rana Tharu attire and ornaments', 'https://english.ratopati.com/story/55054')),
        photo='culture-tharu',
        gallery=('culture-tharu-2', 'culture-tharu-3'),
    ),
    Community(
        slug='sherpa',
        zone='mountains',
        name='Sherpa',
        self_name='Sherpa',
        tagline='Highland Buddhists of the Everest valleys',
        intro=(
            'The Sherpa are a Tibetan people of Nepal’s high mountains who follow the Nyingma school of '
            'Tibetan Buddhism. Monasteries, prayer flags and mani stones mark their villages.'
        ),
        homeland='Solukhumbu (the Everest region), with communities in Dolakha, Sankhuwasabha and Taplejung.',
        language='Sherpa',
        women=(
            Garment('Tongkok and aangi', 'A long-sleeved, floor-length dress, or a sleeveless version (aangi) over a long-sleeved shirt.'),
            Garment('Pangden and gyabtil', 'Colourful striped woollen aprons, front and back, held by an embossed silver buckle (kyetig). Married women wear both.'),
        ),
        men=(
            Garment('Chuba', 'A long-sleeved robe falling just below the knee, tied with a cloth sash (kara) that makes a pouch for carrying things.'),
            Garment('Tetung and kanam', 'A stiff-collared shirt and trousers, traditionally of home-spun wool and raw silk.'),
        ),
        festivals=(
            Festival('Gyalpo Losar', 'February or March', 'The Sherpa New Year.'),
            Festival('Mani Rimdu', 'October or November', 'Masked dances, prayers and feasts at the monasteries of Tengboche, Thame and Chiwong.'),
        ),
        arts=('Masked dance and drama at Mani Rimdu, in thirteen acts',),
        destinations=('everest-region',),
        meet_note='Mani Rimdu at Tengboche Monastery draws Sherpa families in their finest dress.',
        sources=(('Wikipedia: Sherpa people', WIKI + 'Sherpa_people'), ('Wikipedia: Mani Rimdu', WIKI + 'Mani_Rimdu'), COSTUMES),
        photo='culture-sherpa',
    ),
    Community(
        slug='tamang',
        zone='hills',
        name='Tamang',
        self_name='Tamang',
        tagline='Hill villages around the Kathmandu Valley',
        intro=(
            'Tamangs live in the central hills and Himalaya around the Kathmandu Valley. Most are Buddhist, '
            'and their Tamang Selo songs, with a brisk, rhythmic beat, are known across Nepal.'
        ),
        homeland='The central hills and Himalaya around the Kathmandu Valley.',
        language='Tamang, the fifth most-spoken language in Nepal',
        women=(
            Garment('Blouse and patterned sari', 'A black or red blouse with a blue and red sari in horizontal stripes, tied with a yellow patuka.'),
            Garment('Woollen cap', 'A distinctive wool cap, worn by women and men.'),
        ),
        men=(
            Garment('Woollen cap', 'The same distinctive wool cap, worn with traditional dress at festivals.'),
        ),
        festivals=(
            Festival('Sonam Lhosar', 'Month of Magh (late January or February)', 'The Tamang New Year.'),
            Festival('Saga Dawa', 'Late spring', 'A Buddhist festival based on the Buddha’s birthday.'),
        ),
        arts=('Tamang Selo songs and dance, with a brisk rhythm', 'The damphu, a small round goatskin drum', 'Hwai, ritual songs sung by genealogists'),
        sources=(('Wikipedia: Tamang people', WIKI + 'Tamang_people'), COSTUMES),
        photo='culture-tamang',
        gallery=('culture-tamang-2',),
    ),
    Community(
        slug='thakali',
        zone='mountains',
        name='Thakali',
        self_name='Thakali',
        tagline='Traders of the Kali Gandaki valley',
        intro=(
            'The Thakali come from Thak Khola, the Kali Gandaki valley in Mustang. The Thakali set meal, '
            'served in eateries across Nepal, is named after them.'
        ),
        homeland='Thak Khola in Mustang, around Jomsom, Marpha and Tukuche.',
        language='Thakali',
        women=(
            Garment('Blouse and wrap', 'A Nepali-style blouse with a wrap skirt day to day, with a sari for special occasions and warm wool layers in winter.'),
        ),
        men=(),
        festivals=(
            Festival('Lhafewa', 'Once every 12 years', 'The great Thakali festival.'),
            Festival('Toranlha', 'Yearly', 'A festival of ancestor worship.'),
        ),
        arts=('Music on the madal, khaprang and thamken',),
        destinations=('mustang',),
        meet_note='Villages on the Kali Gandaki such as Marpha and Tukuche. Dress and customs differ slightly between Thakali groups.',
        sources=(('Wikipedia: Thakali people', WIKI + 'Thakali_people'), ('Radiant Treks: Thakalis of the Kali Gandaki valley', 'https://radianttreks.com/?p=1486')),
        photo='',
    ),
    Community(
        slug='rai',
        zone='hills',
        name='Rai',
        self_name='Khambu',
        tagline='Kirat people of the eastern hills',
        intro=(
            'The Rai are a Kirat people of eastern Nepal who follow the nature- and ancestor-centred Kirat '
            'religion. Rai is a family of many groups, each with its own language.'
        ),
        homeland='Eastern hills, including Khotang, Bhojpur, Sankhuwasabha, Dhankuta and Okhaldhunga.',
        language='Many Kiranti languages, such as Bantawa, Chamling, Kulung and Thulung',
        women=(
            Garment('Guniu cholo', 'A traditional blouse and wrap, worn for the Sakela dance with small instruments like the binayo hanging at the waist.'),
        ),
        men=(
            Garment('Daura suruwal and pheta', 'The traditional tunic and trousers with a cloth wrapped around the head, often with a khukuri at the waist.'),
        ),
        festivals=(
            Festival('Sakela Ubhauli', 'Full moon of Baisakh (spring)', 'Nature worship as the farming season begins, with the silli dance in a big circle.'),
            Festival('Sakela Udhauli', 'Full moon of Mangsir (late autumn)', 'The same celebration at harvest time.'),
        ),
        arts=('Silli dances that copy farming, birds and animals, to the dhol and jhyamta',),
        sources=(('Wikipedia: Rai people', WIKI + 'Rai_people'), ('Wikipedia: Sakela', WIKI + 'Sakela'), ('Tribhuvan University thesis on Sakela', 'https://elibrary.tucl.edu.np/bitstream/123456789/10322/1/final%20thesis.pdf')),
        photo='culture-rai',
        gallery=('culture-rai-2', 'culture-rai-3'),
    ),
    Community(
        slug='limbu',
        zone='hills',
        name='Limbu',
        self_name='Yakthung',
        tagline='Weavers of Dhaka cloth in the far east',
        intro=(
            'The Limbu, or Yakthung, are a Kirat people of Nepal’s far-eastern hills who follow the Mundhum '
            'oral scripture. Dhaka, the patterned cloth used for the famous Dhaka topi, is their craft.'
        ),
        homeland='Far-eastern hills (Limbuwan), including Taplejung, Panchthar, Terhathum and Ilam.',
        language='Limbu, written in the Sirijunga script',
        women=(
            Garment('Mekhli', 'A long dress of Dhaka cloth with a V-neck or crossover collar.'),
            Garment('Chunglokek and phaoee', 'A blouse and a yellow waistband, worn with a shawl.'),
        ),
        men=(
            Garment('Paga', 'A pointed cap tied at the back with long strips.'),
            Garment('Sungrehba and Dhaka topi', 'A coat and the Dhaka cap, with a scarf (ningkheng).'),
        ),
        festivals=(
            Festival('Chasok Tangnam', 'Full moon of Mangsir (late autumn)', 'The first harvest is offered to the goddess Yuma Sammang.'),
        ),
        arts=(
            'Dhaka weaving on small bamboo and wood hand looms',
            'Yalakma (dhan naach): a slow circle dance of the rice harvest',
            'Kelangma (chyabrung): fast footwork to the beat of a drum',
            'Palam songs',
        ),
        sources=(('Wikipedia: Limbu people', WIKI + 'Limbu_people'), ('Wikipedia: Dhaka fabric', WIKI + 'Dhaka_fabric'), ('Wikipedia: Chasok Tangnam', WIKI + 'Chasok_Tangnam'), COSTUMES),
        photo='',
    ),
    Community(
        slug='maithil',
        zone='plains',
        name='Maithil',
        self_name='Maithil',
        tagline='Mithila art and Janakpur’s festivals',
        intro=(
            'Maithils speak Maithili and live in the Mithila region, which spans Nepal’s Madhesh Province '
            'and northern Bihar in India. Janakpur is held to be the birthplace of the goddess Sita.'
        ),
        homeland='Madhesh Province in the eastern Terai, around Janakpur.',
        language='Maithili',
        women=(
            Garment('Sari for Chhath', 'During Chhath, women wear a pure cotton, unstitched dhoti-style sari.'),
        ),
        men=(
            Garment('Kurta and dhoti', 'Worn with a maroon gamchha (scarf) with a Mithila-painted border.'),
            Garment('Mithila paag', 'The traditional headgear of Mithila.'),
        ),
        festivals=(
            Festival('Chhath', 'Autumn, after Tihar', 'Prayers to the sun at rivers and ponds, at sunset and sunrise.'),
        ),
        arts=('Mithila (Madhubani) painting, traditionally made by women with natural colours, fingers and twigs',),
        sources=(('Wikipedia: Maithils', WIKI + 'Maithils'), ('Wikipedia: Madhubani art', WIKI + 'Madhubani_art')),
        photo='culture-maithil',
        gallery=('culture-maithil-2', 'culture-maithil-3'),
    ),
)

BY_SLUG = {community.slug: community for community in COMMUNITIES}
