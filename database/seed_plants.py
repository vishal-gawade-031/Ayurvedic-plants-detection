import os
import sys
import sqlite3
from pathlib import Path
from werkzeug.security import generate_password_hash

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from src import config

PLANTS_DATA = [
    {
        'slug': 'tulsi',
        'common_name': 'Tulsi (Holy Basil)',
        'scientific_name': 'Ocimum tenuiflorum (Ocimum sanctum)',
        'local_name': 'तुळशी / Holy Basil / Surasa',
        'category': 'Herbs',
        'description': "A sacred erect aromatic perennial herb revered in Ayurveda as the 'Queen of Herbs'. Features purplish-green fragrant leaves with prominent veins, small purple-tinted floral spikes, and an invigorating herbal aroma rich in eugenol.",
        'traditional_uses': 'Supreme adaptogen, supports upper respiratory health (Shwasahara, Kasahara), strengthens cellular immunity, alleviates stress, and pacifies Kapha and Vata doshas.',
        'medicinal_parts': 'Fresh leaves, dried leaf powder, seeds',
        'traditional_preparation': 'Fresh leaf juice (Swarasa) mixed with raw honey; warm water infusion / herbal tea; Tulsi taila (medicated oil).',
        'precautions': 'Avoid very large internal doses during active pregnancy without practitioner supervision. Safe in regular daily intake.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India (API), Part I, Vol. II; Charaka Samhita Sutrasthana Ch. 27.',
        'ai_class_name': 'Tulshi',
        'image_url': '/sample-image/Tulshi/0',
        'image_url_2': '/sample-image/Tulshi/1',
        'image_url_3': '/sample-image/Tulshi/2'
    },
    {
        'slug': 'neem',
        'common_name': 'Neem (Margosa)',
        'scientific_name': 'Azadirachta indica',
        'local_name': 'कडुनिंब / Nimba / Arishta',
        'category': 'Trees',
        'description': 'A hardy, fast-growing evergreen tree native to the Indian subcontinent. Displays serrated pinnate green leaflets, white star-like scented blossoms, and yellow-green oval fruits possessing intense bitter limonoids.',
        'traditional_uses': 'Premier bitter tonic (Tikta Rasa), powerful blood purifier (Raktashodhaka), natural antimicrobial, highly effective in chronic skin disorders (Kushtha), eczema, and dental hygiene.',
        'medicinal_parts': 'Leaves, stem bark, seeds, seed oil (Nimba taila)',
        'traditional_preparation': 'Fresh leaf paste applied topically; Nimba Swarasa; Neem tea decoction; Nimbadi Churna.',
        'precautions': 'Strong cooling and depleting effect in excess. Avoid internal use in infants, debilitated individuals, or during pregnancy.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. II; Charaka Samhita Sutrasthana Ch. 27.',
        'ai_class_name': 'Neem',
        'image_url': '/sample-image/Neem/0',
        'image_url_2': '/sample-image/Neem/1',
        'image_url_3': '/sample-image/Neem/2'
    },
    {
        'slug': 'aloe-vera',
        'common_name': 'Aloe Vera',
        'scientific_name': 'Aloe barbadensis miller',
        'local_name': 'घृतकुमारी / Korphad / Indian Aloe',
        'category': 'Herbs',
        'description': 'A succulent perennial xerophytic herb with thick, fleshy, rosette-arranged leaves with serrated soft spines along the margins. Packed with soothing mucilaginous polysaccharide-rich inner gel.',
        'traditional_uses': 'Deeply hydrates skin, expedites wound healing and minor burns, supports smooth digestive transit, regulates female menstrual cycles, and cools aggravated Pitta dosha.',
        'medicinal_parts': 'Leaf pulp, fresh inner fillet gel, exudate',
        'traditional_preparation': 'Fresh gel extracted directly from mature leaves; Kumari Asava (classical fermented tonic); topical pulp application.',
        'precautions': 'Excessive intake of outer yellow latex (aloin) can trigger abdominal cramps and diarrhea. Avoid raw outer leaf latex during pregnancy.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. III; Bhavaprakasha Nighantu.',
        'ai_class_name': 'AloeVera',
        'image_url': '/sample-image/AloeVera/0',
        'image_url_2': '/sample-image/AloeVera/1',
        'image_url_3': '/sample-image/AloeVera/2'
    },
    {
        'slug': 'amla',
        'common_name': 'Amla (Indian Gooseberry)',
        'scientific_name': 'Phyllanthus emblica (Emblica officinalis)',
        'local_name': 'आमलकी / Dhatri / Indian Gooseberry',
        'category': 'Trees',
        'description': 'A medium-sized deciduous tree renowned in Ayurveda as a premier Rasayana (rejuvenator). Bears light green feathery leaves and round, striated greenish-yellow sour fruits densely packed with heat-stable Vitamin C.',
        'traditional_uses': 'Supreme antioxidant rejuvenator, immunomodulator, promotes hair growth and eyesight, supports healthy liver metabolism, and harmonizes all three doshas (Tridoshahara).',
        'medicinal_parts': 'Fruit pulp, dried pericarp, seeds',
        'traditional_preparation': 'Amalaki Churna (fine powder), fresh fruit juice (Swarasa), Chyawanprash, Triphala formulation.',
        'precautions': 'Very safe in food and therapeutic amounts. Due to sour taste, may cause transient gastric hyperacidity in very sensitive individuals.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. I; Charaka Samhita Chikitsasthana Ch. 1.',
        'ai_class_name': 'Amla',
        'image_url': '/sample-image/Amla/0',
        'image_url_2': '/sample-image/Amla/1',
        'image_url_3': '/sample-image/Amla/2'
    },
    {
        'slug': 'ashwagandha',
        'common_name': 'Ashwagandha',
        'scientific_name': 'Withania somnifera',
        'local_name': 'अश्वगंधा / Indian Ginseng / Asgandh',
        'category': 'Shrubs',
        'description': 'A stout, tomentose evergreen shrub with elliptic leaves, small greenish bell flowers, and bright red berries inside paper calyces. The thick fleshy tuberous roots possess a characteristic earthy horse-like aroma.',
        'traditional_uses': 'World-renowned adaptogen and restorative tonic (Balya), modulates cortisol, improves sleep quality, strengthens neuromuscular vigor, and counters anxiety and fatigue.',
        'medicinal_parts': 'Dried root, root powder',
        'traditional_preparation': 'Root Churna taken with warm milk and ghee; Ashwagandharishta; Ashwagandha Ghrita.',
        'precautions': 'Avoid high doses in acute febrile illnesses, hyperthyroidism without monitoring, or during pregnancy.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. I; Bhavaprakasha Nighantu Guduchyadi Varga.',
        'ai_class_name': 'Ashwagandh',
        'image_url': '/sample-image/Ashwagandh/0',
        'image_url_2': '/sample-image/Ashwagandh/1',
        'image_url_3': '/sample-image/Ashwagandh/2'
    },
    {
        'slug': 'arjuna',
        'common_name': 'Arjuna',
        'scientific_name': 'Terminalia arjuna',
        'local_name': 'अर्जुन / Kakubha / Dhavala',
        'category': 'Trees',
        'description': 'A majestic evergreen riverine tree with smooth, peeling greenish-grey bark, buttressed trunk, oblong leaves, and 5-winged woody fibrous fruits. Revered as the premier cardiac tonic in Ayurveda.',
        'traditional_uses': 'Cardioprotective (Hridaya), strengthens myocardium, helps balance cholesterol profiles, supports vascular elasticity, and accelerates bone fracture healing.',
        'medicinal_parts': 'Stem bark',
        'traditional_preparation': 'Arjuna Ksheerapaka (milk decoction), Arjuna bark powder with honey, Parthadyarishta.',
        'precautions': 'Consult an Ayurvedic or medical physician if already taking prescription anticoagulants or cardiovascular drugs.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. II; Charaka Samhita Chikitsasthana Ch. 26.',
        'ai_class_name': 'Arjuna',
        'image_url': '/sample-image/Arjuna/0',
        'image_url_2': '/sample-image/Arjuna/1',
        'image_url_3': '/sample-image/Arjuna/2'
    },
    {
        'slug': 'brahmi',
        'common_name': 'Brahmi (Water Hyssop)',
        'scientific_name': 'Bacopa monnieri',
        'local_name': 'ब्राह्मी / Jalnaveri / Nirbrahmi',
        'category': 'Herbs',
        'description': 'A delicate, creeping succulent perennial herb growing in wet marshy soils. Bears small, rounded, fleshy obovate leaves and tiny light purple or white 4-petaled blossoms.',
        'traditional_uses': 'Premier Medhya Rasayana (nootropic brain tonic), sharpens cognition, enhances memory retention, relieves mental exhaustion, and stabilizes nervous anxiety.',
        'medicinal_parts': 'Whole herb, aerial parts',
        'traditional_preparation': 'Fresh juice (Swarasa) with ghee; Brahmi Ghrita; Brahmi Taila for head massage; dry leaf tea.',
        'precautions': 'May cause mild nausea on an empty stomach; best consumed with healthy fats (ghee or milk).',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. II; Sushruta Samhita Chikitsasthana.',
        'ai_class_name': 'Brahmi',
        'image_url': '/sample-image/Brahmi/0',
        'image_url_2': '/sample-image/Brahmi/1',
        'image_url_3': '/sample-image/Brahmi/2'
    },
    {
        'slug': 'giloy',
        'common_name': 'Giloy (Guduchi)',
        'scientific_name': 'Tinospora cordifolia',
        'local_name': 'गिलोय / अमृता / Guduchi',
        'category': 'Climbers',
        'description': "A large, deciduous climbing shrub with heart-shaped (cordate) membranous leaves, succulent grooved stems with corky bark, and aerial roots. Called 'Amrita' meaning celestial nectar.",
        'traditional_uses': 'Immune enhancer (Rasayana), relieves chronic low-grade fevers (Jwarahara), liver detoxifier, purifies blood, and aids in regulating blood sugar.',
        'medicinal_parts': 'Mature succulent stem',
        'traditional_preparation': 'Guduchi Satva (purified white starch extract), stem decoction (Kashayam), Giloy Swarasa.',
        'precautions': 'May lower blood glucose levels; diabetic patients taking insulin should monitor levels.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. I; Charaka Samhita Sutrasthana Ch. 4.',
        'ai_class_name': 'Giloy',
        'image_url': '/sample-image/Giloy/0',
        'image_url_2': '/sample-image/Giloy/1',
        'image_url_3': '/sample-image/Giloy/2'
    },
    {
        'slug': 'shatavari',
        'common_name': 'Shatavari (Wild Asparagus)',
        'scientific_name': 'Asparagus racemosus',
        'local_name': 'शतावरी / Shatmuli / Bahusuta',
        'category': 'Climbers',
        'description': 'A woody climbing perennial plant with needle-like photosynthetic cladodes, small white scented flowers, and a large cluster of swollen, fascicled, spindle-shaped tuberous roots.',
        'traditional_uses': 'Premier female reproductive tonic (Rasayana), stimulates healthy lactation (Stanyajanana), calms gastric acidity, nourishes dry tissues, and soothes Pitta and Vata.',
        'medicinal_parts': 'Tuberous roots',
        'traditional_preparation': 'Root Churna taken with warm milk and honey; Shatavari Ghrita; Shatavaryadi Kashayam.',
        'precautions': 'Use caution in patients with known sensitivities to asparagus or congestive fluid retention.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. IV; Bhavaprakasha Nighantu Guduchyadi Varga.',
        'ai_class_name': 'Shatavari',
        'image_url': '/sample-image/Shatavari/0',
        'image_url_2': '/sample-image/Shatavari/1',
        'image_url_3': '/sample-image/Shatavari/2'
    },
    {
        'slug': 'turmeric',
        'common_name': 'Turmeric (Haldi)',
        'scientific_name': 'Curcuma longa',
        'local_name': 'हळद / Haridra / Golden Spice',
        'category': 'Spices',
        'description': 'A perennial herbaceous plant of the ginger family with broad ovate leaves and vibrant cylindrical flower spikes. The underground rhizomes are bright orange-yellow and rich in curcumin.',
        'traditional_uses': 'Supreme anti-inflammatory, antimicrobial, promotes wound healing, improves complexion (Varnya), cleanses blood, and supports joint mobility.',
        'medicinal_parts': 'Cured dried rhizome, fresh rhizome',
        'traditional_preparation': 'Haridra Churna taken with warm milk (Golden Milk); Haridra Khanda; topical paste with sandalwood.',
        'precautions': 'High therapeutic doses contraindicated in obstructive gallstones or acute biliary blockage.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. I; Charaka Samhita Sutrasthana Ch. 4.',
        'ai_class_name': 'Turmeric',
        'image_url': '/sample-image/Turmeric/0',
        'image_url_2': '/sample-image/Turmeric/1',
        'image_url_3': '/sample-image/Turmeric/2'
    },
    {
        'slug': 'ginger',
        'common_name': 'Ginger (Adrak / Shunthi)',
        'scientific_name': 'Zingiber officinale',
        'local_name': 'आले / सुंठ / Ardraka',
        'category': 'Spices',
        'description': 'A perennial reed-like herb with narrow lanceolate leaves and aromatic tuberous underground rhizomes known for their pungent spicy zing and digestive warmth.',
        'traditional_uses': 'Ignites digestive fire (Deepana-Pachana), relieves nausea, motion sickness, chills, cough, and joint inflammation; balances Kapha and Vata.',
        'medicinal_parts': 'Fresh rhizome (Adraka), dried rhizome (Shunthi)',
        'traditional_preparation': 'Fresh juice with honey and rock salt; dry ginger tea; Trikatu compound formulation.',
        'precautions': 'Caution in bleeding disorders, acute gastric ulcers, or high hyperacidity.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. I; Bhavaprakasha Haritakyadi Varga.',
        'ai_class_name': 'Ginger',
        'image_url': '/sample-image/Ginger/0',
        'image_url_2': '/sample-image/Ginger/1',
        'image_url_3': '/sample-image/Ginger/2'
    },
    {
        'slug': 'garlic',
        'common_name': 'Garlic (Lahsun)',
        'scientific_name': 'Allium sativum',
        'local_name': 'लसूण / Rasona / Mahaushadha',
        'category': 'Spices',
        'description': 'A bulbous perennial herb with linear flat leaves and compound underground bulbs consisting of individual cloves enclosed in white papery tunics, rich in allicin.',
        'traditional_uses': 'Cardiovascular support, regulates blood pressure and lipid metabolism, antimicrobial, relieves joint stiffness and deep musculoskeletal Vata disorders.',
        'medicinal_parts': 'Bulbs, cloves, essential oil',
        'traditional_preparation': 'Rasona Ksheerapaka (garlic boiled in milk and water); crushed raw cloves with ghee; Lasunadi Vati.',
        'precautions': 'Avoid high intake before major surgical procedures due to mild antiplatelet effects.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. III; Charaka Samhita Chikitsasthana.',
        'ai_class_name': 'Garlic',
        'image_url': '/sample-image/Garlic/0',
        'image_url_2': '/sample-image/Garlic/1',
        'image_url_3': '/sample-image/Garlic/2'
    },
    {
        'slug': 'clove',
        'common_name': 'Clove (Laung)',
        'scientific_name': 'Syzygium aromaticum',
        'local_name': 'लवंग / Lavanga / Devakusuma',
        'category': 'Spices',
        'description': 'A tropical evergreen pyramid-shaped tree with glossy ovate leaves and clusters of unopened aromatic flower buds that turn crimson-brown upon drying.',
        'traditional_uses': 'Local dental anesthetic and oral analgesic, soothes toothache, relieves dry cough, eases bloating, and refreshes mouth breath.',
        'medicinal_parts': 'Dried unopened flower buds, clove oil (Lavanga taila)',
        'traditional_preparation': 'Whole bud chewed slowly; essential oil applied via cotton swab; Lavangadi Vati.',
        'precautions': 'Undiluted pure clove oil can cause mucosal burns on sensitive gums; always dilute.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. I; Bhavaprakasha Karpuradi Varga.',
        'ai_class_name': 'Clove',
        'image_url': '/sample-image/Clove/0',
        'image_url_2': '/sample-image/Clove/1',
        'image_url_3': '/sample-image/Clove/2'
    },
    {
        'slug': 'cinnamon',
        'common_name': 'Cinnamon (Dalchini)',
        'scientific_name': 'Cinnamomum verum (Cinnamomum zeylanicum)',
        'local_name': 'दालचिनी / Twak / Varanga',
        'category': 'Trees',
        'description': 'A bushy evergreen laurel tree with leathery oval leaves and highly aromatic, sweet, delicately textured inner bark harvested and rolled into quills.',
        'traditional_uses': 'Warms metabolic digestive fire, balances blood sugar levels, clears throat congestion, and stimulates peripheral circulation.',
        'medicinal_parts': 'Inner bark, bark oil',
        'traditional_preparation': 'Bark powder infused into warm water; Sitopaladi Churna component; culinary spice.',
        'precautions': 'High therapeutic doses should be avoided during pregnancy.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. I; Dhanvantari Nighantu.',
        'ai_class_name': 'Cinnamon',
        'image_url': '/sample-image/Cinnamon/0',
        'image_url_2': '/sample-image/Cinnamon/1',
        'image_url_3': '/sample-image/Cinnamon/2'
    },
    {
        'slug': 'cardamom',
        'common_name': 'Cardamom (Elaichi)',
        'scientific_name': 'Elettaria cardamomum',
        'local_name': 'वेलची / Ela / Sukshmaila',
        'category': 'Spices',
        'description': 'A perennial herbaceous reed-like plant with broad sword-shaped leaves and prostrate flowering stems producing green three-sided papery seed pods with aromatic black seeds.',
        'traditional_uses': 'Cooling aromatic carminative (Tridoshahara), relieves digestive nausea, halitosis, acid reflux, and urinary burning sensations.',
        'medicinal_parts': 'Dried mature fruit pods, seeds',
        'traditional_preparation': 'Crushed seeds infused into herbal teas; Eladi Vati; culinary digestive garnish.',
        'precautions': 'Generally very safe and well tolerated across all ages.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. I; Charaka Samhita Sutrasthana Ch. 4.',
        'ai_class_name': 'Cardamom',
        'image_url': '/sample-image/Cardamom/0',
        'image_url_2': '/sample-image/Cardamom/1',
        'image_url_3': '/sample-image/Cardamom/2'
    },
    {
        'slug': 'cumin',
        'common_name': 'Cumin (Jeera)',
        'scientific_name': 'Cuminum cyminum',
        'local_name': 'जिरे / Jiraka / Shvetajiraka',
        'category': 'Spices',
        'description': 'A slender, much-branched annual herb with thread-like dissected leaves and umbrella-like umbels of white flowers yielding elongated ridged aromatic seeds.',
        'traditional_uses': 'Essential digestive carminative (Deepana-Pachana), eliminates intestinal gas, promotes postpartum lactation, and aids nutrient assimilation.',
        'medicinal_parts': 'Dried seeds',
        'traditional_preparation': 'Jeera water (seeds boiled in water); roasted seed powder with buttermilk; Jirakadyarishta.',
        'precautions': 'Very safe; excessive raw consumption can cause mild stomach warmth in Pitta types.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. I; Bhavaprakasha Haritakyadi Varga.',
        'ai_class_name': 'Cumin',
        'image_url': '/sample-image/Cumin/0',
        'image_url_2': '/sample-image/Cumin/1',
        'image_url_3': '/sample-image/Cumin/2'
    },
    {
        'slug': 'coriander',
        'common_name': 'Coriander (Dhaniya)',
        'scientific_name': 'Coriandrum sativum',
        'local_name': 'कोथिंबीर / Dhanyaka / Kustumbari',
        'category': 'Herbs',
        'description': 'An annual herbaceous plant bearing finely divided variable leaves and tiny pinkish-white blossoms yielding globular, ribbed aromatic schizocarp fruits.',
        'traditional_uses': 'Cooling diuretic, relieves urinary burning, alleviates excessive thirst (Trishna), balances Pitta digestive fires without aggravating heat.',
        'medicinal_parts': 'Fresh leaves, dried ripe fruits (seeds)',
        'traditional_preparation': 'Dhanyaka Hima (cold overnight seed infusion); fresh leaf juice with cumin; culinary seasoning.',
        'precautions': 'Safe in culinary and standard medicinal use; rare allergic contact dermatitis.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. I; Charaka Samhita Sutrasthana Ch. 4.',
        'ai_class_name': 'Coriander',
        'image_url': '/sample-image/Coriander/0',
        'image_url_2': '/sample-image/Coriander/1',
        'image_url_3': '/sample-image/Coriander/2'
    },
    {
        'slug': 'curry-leaf',
        'common_name': 'Curry Leaf (Kadi Patta)',
        'scientific_name': 'Murraya koenigii',
        'local_name': 'कढीपत्ता / Surabhinimba / Girinimba',
        'category': 'Shrubs',
        'description': 'A small aromatic subtropical tree or shrub bearing pinnate foliage with 11-21 asymmetrical shiny green leaflets that release an unmistakable pungent fragrance.',
        'traditional_uses': 'Strengthens liver function, aids carbohydrate and lipid metabolism, stimulates hair pigmentation, and soothes diarrhea and dysentery.',
        'medicinal_parts': 'Fresh leaves, bark, roots',
        'traditional_preparation': 'Fresh leaf paste mixed in buttermilk; infused hair oil; freshly tempered in daily meals.',
        'precautions': 'Non-toxic and universally consumed as culinary and medicinal food.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. IV; Dhanvantari Nighantu.',
        'ai_class_name': 'CurryLeaf',
        'image_url': '/sample-image/CurryLeaf/0',
        'image_url_2': '/sample-image/CurryLeaf/1',
        'image_url_3': '/sample-image/CurryLeaf/2'
    },
    {
        'slug': 'mint',
        'common_name': 'Mint (Pudina)',
        'scientific_name': 'Mentha spicata / Mentha arvensis',
        'local_name': 'पुदिना / Spearmint / Pudina',
        'category': 'Herbs',
        'description': 'A vigorous creeping aromatic perennial herb with square stems, serrated opposite leaves, and rich volatile menthol oil providing an instantly crisp sensation.',
        'traditional_uses': 'Cooling digestive carminative, alleviates nausea and morning sickness, soothes spasmodic abdominal cramps, and clears congested sinuses.',
        'medicinal_parts': 'Fresh leaves, aerial parts, Pudina taila',
        'traditional_preparation': 'Fresh leaf juice with rock salt and lime; Pudina Arka (distillate); soothing herbal infusion.',
        'precautions': 'Concentrated mint oil can trigger esophageal reflux in severe GERD sufferers.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. II; Dhanvantari Nighantu.',
        'ai_class_name': 'Mint',
        'image_url': '/sample-image/Mint/0',
        'image_url_2': '/sample-image/Mint/1',
        'image_url_3': '/sample-image/Mint/2'
    },
    {
        'slug': 'lemongrass',
        'common_name': 'Lemongrass',
        'scientific_name': 'Cymbopogon citratus',
        'local_name': 'गवती चहा / Rohisha / Bhustrina',
        'category': 'Herbs',
        'description': 'A tall perennial clumping grass with aromatic arching strap-shaped bluish-green leaves that yield a crisp, refreshing citrus-lemon bouquet when crushed.',
        'traditional_uses': 'Relieves cold and flu symptoms, promotes gentle diaphoresis (sweating) to break fevers, eases digestive spasms, and alleviates headache tension.',
        'medicinal_parts': 'Foliage, stalks, essential oil',
        'traditional_preparation': 'Decoction of fresh or dried blades with ginger; aromatic herbal tea; essential oil diffusion.',
        'precautions': 'Avoid therapeutic doses of concentrated essential oil orally during pregnancy.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. III; Bhavaprakasha Guduchyadi Varga.',
        'ai_class_name': 'Lemongrass',
        'image_url': '/sample-image/Lemongrass/0',
        'image_url_2': '/sample-image/Lemongrass/1',
        'image_url_3': '/sample-image/Lemongrass/2'
    },
    {
        'slug': 'fenugreek',
        'common_name': 'Fenugreek (Methi)',
        'scientific_name': 'Trigonella foenum-graecum',
        'local_name': 'मेथी / Methika / Chandrika',
        'category': 'Herbs',
        'description': 'An annual leguminous herb with trifoliate clover-like leaves, small yellowish-white pea flowers, and slender beaked pods containing hard golden-yellow rhombic seeds.',
        'traditional_uses': 'Modulates blood sugar spikes and insulin response, relieves postpartum pain, stimulates breast milk supply, and reduces joint stiffness.',
        'medicinal_parts': 'Seeds, fresh tender leaves',
        'traditional_preparation': 'Overnight soaked seed water; Methi modak / laddus; sprout consumption.',
        'precautions': 'Excessive intake can cause uterine contractions; avoid high medicinal doses during pregnancy.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. II; Bhavaprakasha Haritakyadi Varga.',
        'ai_class_name': 'Fenugreek',
        'image_url': '/sample-image/Fenugreek/0',
        'image_url_2': '/sample-image/Fenugreek/1',
        'image_url_3': '/sample-image/Fenugreek/2'
    },
    {
        'slug': 'licorice',
        'common_name': 'Licorice (Mulethi)',
        'scientific_name': 'Glycyrrhiza glabra',
        'local_name': 'ज्येष्ठमध / Yashtimadhu / Madhuka',
        'category': 'Shrubs',
        'description': 'A herbaceous perennial legume with pinnate leaves, purple-blue flowers, and extensive stoloniferous sweet roots containing glycyrrhizin, fifty times sweeter than sucrose.',
        'traditional_uses': 'Soothes irritated vocal cords and sore throats (Kanthya), heals gastric ulcers, acts as a gentle demulcent, and enhances cognitive endurance.',
        'medicinal_parts': 'Dried stolons and roots',
        'traditional_preparation': 'Root powder boiled with milk or water; Yashtimadhu Ghrita; Yashti churna with honey.',
        'precautions': 'Prolonged high dosage may cause potassium depletion and elevated blood pressure.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. I; Charaka Samhita Sutrasthana Ch. 4.',
        'ai_class_name': 'Licorice',
        'image_url': '/sample-image/Licorice/0',
        'image_url_2': '/sample-image/Licorice/1',
        'image_url_3': '/sample-image/Licorice/2'
    },
    {
        'slug': 'haritaki',
        'common_name': 'Haritaki (Harad)',
        'scientific_name': 'Terminalia chebula',
        'local_name': 'हिरडा / Abhaya / Haritaki',
        'category': 'Trees',
        'description': "A large deciduous tree known in classical lore as the 'Mother of All Herbs'. Produces ovate leaves and ribbed yellowish-brown drupe fruits possessing five of the six tastes.",
        'traditional_uses': 'Supreme colon cleanser and rejuvenator, gently relieves constipation (Anulomana), clears metabolic toxins (Ama), and sharpens senses.',
        'medicinal_parts': 'Fruit pericarp',
        'traditional_preparation': 'Haritaki Churna with seasonal adjuvants (Ritu Haritaki); core Triphala constituent.',
        'precautions': 'Contraindicated in severe acute dehydration, acute exhaustion, or pregnancy.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. I; Charaka Samhita Chikitsasthana Ch. 1.',
        'ai_class_name': 'Haritaki',
        'image_url': '/sample-image/Haritaki/0',
        'image_url_2': '/sample-image/Haritaki/1',
        'image_url_3': '/sample-image/Haritaki/2'
    },
    {
        'slug': 'bibhitaki',
        'common_name': 'Bibhitaki (Baheda)',
        'scientific_name': 'Terminalia bellirica',
        'local_name': 'बेहडा / Vibhitaka / Kalidruma',
        'category': 'Trees',
        'description': 'A large stately deciduous forest tree with large obovate leaves clustered at the branch ends and brownish-grey velvety globular drupes with a hard stone inside.',
        'traditional_uses': 'Liquefies stubborn bronchial mucus, cleanses lungs (Kaphahara), enhances vocal clarity, nourishes hair roots, and forms the third pillar of Triphala.',
        'medicinal_parts': 'Mature fruit pericarp',
        'traditional_preparation': 'Bibhitaki Churna mixed with raw honey; Talisadi Churna constituent; Triphala decoction.',
        'precautions': 'Astringent action may cause dryness in high doses if taken without honey or ghee.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. I; Bhavaprakasha Haritakyadi Varga.',
        'ai_class_name': 'Bibhitaki',
        'image_url': '/sample-image/Bibhitaki/0',
        'image_url_2': '/sample-image/Bibhitaki/1',
        'image_url_3': '/sample-image/Bibhitaki/2'
    },
    {
        'slug': 'bael',
        'common_name': 'Bael (Bilva / Golden Apple)',
        'scientific_name': 'Aegle marmelos',
        'local_name': 'बेल / Bilva / Shivadruma',
        'category': 'Trees',
        'description': "A sacred deciduous tree with trifoliate aromatic leaves representing Lord Shiva's trident. Produces hard woody-shelled spherical fruits filled with fragrant sweet orange mucilaginous pulp.",
        'traditional_uses': 'Premier Ayurvedic remedy for chronic diarrhea, dysentery, irritable bowel syndrome, and balancing Kapha and Vata in gastrointestinal tract.',
        'medicinal_parts': 'Unripe fruit pulp, mature leaves, root bark',
        'traditional_preparation': 'Bilva fruit jam (Avaleha), dried fruit slice decoction, fresh leaf juice with black pepper.',
        'precautions': 'Excessive consumption of ripe fruit can cause flatulence in weak digestions.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. I; Charaka Samhita Sutrasthana Ch. 4.',
        'ai_class_name': None,
        'image_url': '/static/images/plants/bael_1.png',
        'image_url_2': '/static/images/plants/bael_2.png',
        'image_url_3': '/static/images/plants/bael_3.png'
    },
    {
        'slug': 'banyan',
        'common_name': 'Banyan Tree (Vata / Nyagrodha)',
        'scientific_name': 'Ficus benghalensis',
        'local_name': 'वड / Vata / Nyagrodha',
        'category': 'Trees',
        'description': 'A gigantic sacred evergreen tree that spreads across vast ground via aerial prop roots that anchor into secondary trunks. Bears glossy leathery oval leaves and bright red paired figs.',
        'traditional_uses': 'Deeply astringent (Kashaya Rasa), firms bleeding gums, purifies blood, controls vaginal discharges (Leucorrhea), and calms inflammatory diarrhea.',
        'medicinal_parts': 'Stem bark, aerial root tips, milky latex, tender buds',
        'traditional_preparation': 'Bark decoction (Kashayam) used as vaginal wash or oral gargle; Nyagrodhadi Churna.',
        'precautions': 'Astringent property may aggravate constipation if taken in excessive internal doses.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. III; Sushruta Samhita Sutrasthana Ch. 38.',
        'ai_class_name': None,
        'image_url': '/static/images/plants/banyan_1.png',
        'image_url_2': '/static/images/plants/banyan_2.png',
        'image_url_3': '/static/images/plants/banyan_3.png'
    },
    {
        'slug': 'castor',
        'common_name': 'Castor (Eranda)',
        'scientific_name': 'Ricinus communis',
        'local_name': 'एरंड / Gandharvahasta / Eranda',
        'category': 'Shrubs',
        'description': 'A robust fast-growing semi-woody shrub with large palmately lobed leaves with 7-9 serrated lobes, spiny fruit capsules, and marbled seeds containing ricinoleic acid.',
        'traditional_uses': 'Supreme medicine for deep seated Vata disorders and severe joint stiffness; premier purgative to expel Ama and toxins from the gut and joints.',
        'medicinal_parts': 'Purified cold-pressed seed oil (Eranda taila), roots, leaves',
        'traditional_preparation': 'Warm castor oil taken with ginger tea; Erandamooladi Kashayam; leaf poultice for joints.',
        'precautions': 'Raw castor seeds contain lethal ricin and must NEVER be consumed. Use only pharmaceutical grade cold-pressed oil. Contraindicated in pregnancy.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. I; Charaka Samhita Sutrasthana Ch. 25.',
        'ai_class_name': None,
        'image_url': '/static/images/plants/castor_1.png',
        'image_url_2': '/static/images/plants/castor_2.png',
        'image_url_3': '/static/images/plants/castor_3.png'
    },
    {
        'slug': 'bhringraj',
        'common_name': 'Bhringraj (False Daisy)',
        'scientific_name': 'Eclipta alba (Eclipta prostrata)',
        'local_name': 'भृंगराज / Kesharaja / Tekarajah',
        'category': 'Herbs',
        'description': 'A moisture-loving creeping annual herb with cylindrical hairy stems, opposite lanceolate leaves, and small daisy-like white solitary flower heads.',
        'traditional_uses': "Celebrated 'Ruler of the Hair' (Kesharaja), prevents hair loss and premature graying, detoxifies the liver and spleen, and sharpens visual acuity.",
        'medicinal_parts': 'Whole plant, fresh leaf juice',
        'traditional_preparation': 'Bhringraj Taila (infused sesame oil); Bhringrajasava; fresh juice with honey.',
        'precautions': 'Safe in oral and topical usage; standard therapeutic dosages recommended.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. II; Bhavaprakasha Guduchyadi Varga.',
        'ai_class_name': None,
        'image_url': '/static/images/plants/bhringraj_1.png',
        'image_url_2': '/static/images/plants/bhringraj_2.png',
        'image_url_3': '/static/images/plants/bhringraj_3.png'
    },
    {
        'slug': 'bala',
        'common_name': 'Bala (Country Mallow)',
        'scientific_name': 'Sida cordifolia',
        'local_name': 'बला / Khareti / Samanga',
        'category': 'Shrubs',
        'description': "An erect downy perennial shrub with small heart-shaped serrated leaves, velvety yellow solitary flowers, and woody fibrous roots. 'Bala' translates to strength.",
        'traditional_uses': 'Nourishes muscle tissues, strengthens neuromuscular disorders (facial palsy, sciatica, muscular atrophy), increases stamina, and pacifies Vata.',
        'medicinal_parts': 'Roots, whole herb, seeds',
        'traditional_preparation': 'Ksheerabala Taila (medicated oil in milk), Balarishta, Bala Churna with milk.',
        'precautions': 'Contains trace natural ephedrine alkaloids; use cautiously with stimulant medications.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. II; Charaka Samhita Sutrasthana Ch. 4.',
        'ai_class_name': None,
        'image_url': '/static/images/plants/bala_1.png',
        'image_url_2': '/static/images/plants/bala_2.png',
        'image_url_3': '/static/images/plants/bala_3.png'
    },
    {
        'slug': 'bakuchi',
        'common_name': 'Bakuchi (Babchi / Somaraji)',
        'scientific_name': 'Psoralea corylifolia (Cullen corylifolium)',
        'local_name': 'बाकुची / Somaraji / Kushthaghni',
        'category': 'Herbs',
        'description': 'An erect annual herb with gland-dotted ovate leaves, bluish-purple flowers, and small black indehiscent seeds containing psoralen, which stimulates melanin synthesis under sunlight.',
        'traditional_uses': 'Supreme Ayurvedic treatment for vitiligo (Shvitra), leukoderma, and psoriasis; stimulates melanocytes to repigment pale skin patches.',
        'medicinal_parts': 'Dried seeds, seed oil (Bakuchi taila)',
        'traditional_preparation': 'Bakuchi seed oil applied topically followed by early morning mild sun exposure; Somaraji Taila.',
        'precautions': 'Phototoxic: excessive sun exposure after application can cause severe blistering. Strictly follow dosage.',
        'reference_sources': 'Ayurvedic Pharmacopoeia of India, Part I, Vol. I; Charaka Samhita Chikitsasthana Ch. 7.',
        'ai_class_name': None,
        'image_url': '/static/images/plants/bakuchi_1.png',
        'image_url_2': '/static/images/plants/bakuchi_2.png',
        'image_url_3': '/static/images/plants/bakuchi_3.png'
    }
]

def upgrade_and_seed():
    db_path = config.SQLITE_DB_PATH
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    # 1. Users Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username VARCHAR(80) NOT NULL UNIQUE,
        email VARCHAR(120) NOT NULL UNIQUE,
        full_name VARCHAR(150) NOT NULL,
        password_hash VARCHAR(255) NOT NULL,
        role VARCHAR(20) DEFAULT 'user',
        status VARCHAR(20) DEFAULT 'active',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 2. Comprehensive 50 Plants Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS plants (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        slug VARCHAR(100) NOT NULL UNIQUE,
        common_name VARCHAR(120) NOT NULL,
        scientific_name VARCHAR(150) NOT NULL,
        local_name VARCHAR(150) NOT NULL,
        category VARCHAR(50) NOT NULL,
        description TEXT NOT NULL,
        traditional_uses TEXT NOT NULL,
        medicinal_parts VARCHAR(200) NOT NULL,
        traditional_preparation TEXT,
        precautions TEXT,
        reference_sources TEXT,
        image_url TEXT,
        image_url_2 TEXT,
        image_url_3 TEXT,
        image_url_4 TEXT,
        ai_class_name VARCHAR(100),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Ensure image_url_4 column exists if table already existed
    cursor.execute("PRAGMA table_info(plants)")
    current_cols = [r[1] for r in cursor.fetchall()]
    if "image_url_4" not in current_cols:
        cursor.execute("ALTER TABLE plants ADD COLUMN image_url_4 TEXT")

    # 3. Favorites Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS favorites (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        plant_id INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY (plant_id) REFERENCES plants(id) ON DELETE CASCADE,
        UNIQUE(user_id, plant_id)
    );
    """)

    # 4. Identification History Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS identification_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        plant_id INTEGER,
        predicted_class VARCHAR(100) NOT NULL,
        image_path TEXT,
        confidence REAL NOT NULL,
        confidence_percent REAL NOT NULL,
        is_accepted BOOLEAN DEFAULT 1,
        inference_time_ms REAL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
        FOREIGN KEY (plant_id) REFERENCES plants(id) ON DELETE SET NULL
    );
    """)

    # 5. Feedback Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        history_id INTEGER,
        plant_id INTEGER,
        is_helpful BOOLEAN NOT NULL,
        reason TEXT,
        comment TEXT,
        status VARCHAR(20) DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
        FOREIGN KEY (plant_id) REFERENCES plants(id) ON DELETE SET NULL
    );
    """)

    # 6. System Settings Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS system_settings (
        key VARCHAR(80) PRIMARY KEY,
        value TEXT NOT NULL,
        description TEXT,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 7. Password Resets Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS password_resets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        reset_code VARCHAR(10) NOT NULL,
        expires_at TIMESTAMP NOT NULL,
        used BOOLEAN DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    """)

    # Seed Default Users
    # Admin
    admin_pw = generate_password_hash("admin123")
    cursor.execute("""
    INSERT OR IGNORE INTO users (id, username, email, full_name, password_hash, role, status)
    VALUES (1, 'admin', 'admin@ayurleaf.com', 'System Administrator', ?, 'admin', 'active')
    """, (admin_pw,))

    # Regular User
    user_pw = generate_password_hash("user123")
    cursor.execute("""
    INSERT OR IGNORE INTO users (id, username, email, full_name, password_hash, role, status)
    VALUES (2, 'botanist', 'user@ayurleaf.com', 'Dr. Shruthi Sharma', ?, 'user', 'active')
    """, (user_pw,))

    # Seed Curated Plants (Idempotent insert or update - preserves custom admin-added plants)
    for p in PLANTS_DATA:
        img_4 = p.get("image_url_4") or p.get("image_url")
        cursor.execute("""
        INSERT INTO plants (
            slug, common_name, scientific_name, local_name, category,
            description, traditional_uses, medicinal_parts, traditional_preparation,
            precautions, reference_sources, image_url, image_url_2, image_url_3, image_url_4, ai_class_name
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(slug) DO UPDATE SET
            common_name=excluded.common_name,
            scientific_name=excluded.scientific_name,
            local_name=excluded.local_name,
            category=excluded.category,
            description=excluded.description,
            traditional_uses=excluded.traditional_uses,
            medicinal_parts=excluded.medicinal_parts,
            traditional_preparation=excluded.traditional_preparation,
            precautions=excluded.precautions,
            reference_sources=excluded.reference_sources,
            image_url=excluded.image_url,
            image_url_2=excluded.image_url_2,
            image_url_3=excluded.image_url_3,
            image_url_4=excluded.image_url_4,
            ai_class_name=excluded.ai_class_name;
        """, (
            p["slug"], p["common_name"], p["scientific_name"], p["local_name"], p["category"],
            p["description"], p["traditional_uses"], p["medicinal_parts"], p["traditional_preparation"],
            p["precautions"], p["reference_sources"], p["image_url"], p["image_url_2"], p["image_url_3"],
            img_4, p["ai_class_name"]
        ))

    # Seed System Settings
    settings = [
        ("app_name", "AyurLeaf Medicinal Plant Identification System", "Display name of the application"),
        ("confidence_threshold", "40", "Minimum confidence percentage required for accepted identification"),
        ("max_upload_size_mb", "10", "Maximum uploaded image file size in Megabytes"),
        ("maintenance_mode", "false", "Toggle system maintenance mode"),
        ("allow_guest_scans", "true", "Allow unauthenticated visitors to identify plants"),
    ]
    for key, val, desc in settings:
        cursor.execute("""
        INSERT OR IGNORE INTO system_settings (key, value, description)
        VALUES (?, ?, ?)
        """, (key, val, desc))

    # Seed initial sample favorites & history for Dr. Shruthi (user_id=2) if none exist
    cursor.execute("SELECT COUNT(*) FROM favorites WHERE user_id = 2")
    if cursor.fetchone()[0] == 0:
        cursor.execute("SELECT id FROM plants WHERE slug IN ('tulsi', 'neem', 'aloe-vera', 'amla')")
        fav_plant_ids = [r[0] for r in cursor.fetchall()]
        for pid in fav_plant_ids:
            cursor.execute("INSERT OR IGNORE INTO favorites (user_id, plant_id) VALUES (2, ?)", (pid,))

    cursor.execute("SELECT COUNT(*) FROM identification_history")
    if cursor.fetchone()[0] == 0:
        # Seed realistic identifications
        cursor.execute("SELECT id FROM plants WHERE slug = 'neem'")
        neem_id = cursor.fetchone()[0]
        cursor.execute("SELECT id FROM plants WHERE slug = 'tulsi'")
        tulsi_id = cursor.fetchone()[0]
        cursor.execute("SELECT id FROM plants WHERE slug = 'amla'")
        amla_id = cursor.fetchone()[0]

        cursor.execute("""
        INSERT INTO identification_history (user_id, plant_id, predicted_class, image_path, confidence, confidence_percent, is_accepted, inference_time_ms)
        VALUES (2, ?, 'Neem', 'Kadunimb_1.png', 0.946, 94.6, 1, 23.4)
        """, (neem_id,))
        h1_id = cursor.lastrowid

        cursor.execute("""
        INSERT INTO identification_history (user_id, plant_id, predicted_class, image_path, confidence, confidence_percent, is_accepted, inference_time_ms)
        VALUES (2, ?, 'Tulshi', 'tulashi_1.png', 0.962, 96.2, 1, 21.8)
        """, (tulsi_id,))
        h2_id = cursor.lastrowid

        cursor.execute("""
        INSERT INTO identification_history (user_id, plant_id, predicted_class, image_path, confidence, confidence_percent, is_accepted, inference_time_ms)
        VALUES (2, ?, 'Amla', 'Amla_1.png', 0.885, 88.5, 1, 25.1)
        """, (amla_id,))
        h3_id = cursor.lastrowid

        # Seed sample feedback
        cursor.execute("""
        INSERT INTO feedback (user_id, history_id, plant_id, is_helpful, reason, comment, status)
        VALUES (2, ?, ?, 1, NULL, 'Identified my garden Neem tree leaves accurately within 25 milliseconds!', 'reviewed')
        """, (h1_id, neem_id))

        cursor.execute("""
        INSERT INTO feedback (user_id, history_id, plant_id, is_helpful, reason, comment, status)
        VALUES (2, ?, ?, 1, NULL, 'Verified Holy Basil (Krishna Tulsi) sample perfectly with classical uses.', 'resolved')
        """, (h2_id, tulsi_id))

    conn.commit()

    # Verify counts
    cursor.execute("SELECT COUNT(*) FROM plants")
    plant_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM users")
    user_count = cursor.fetchone()[0]
    conn.close()

    print(f"[Seed] Successfully seeded {plant_count} plants and {user_count} users into AyurLeaf DB.")
    return plant_count

if __name__ == "__main__":
    upgrade_and_seed()
