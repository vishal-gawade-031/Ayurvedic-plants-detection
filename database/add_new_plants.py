import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "ayurleaf.db"

NEW_PLANTS_MONOGRAPHS = [
    (
        "Arnica",
        "Arnica montana",
        "Arnica, Mountain Daisy, Wolf's Bane",
        "Asteraceae",
        "A perennial mountain herb with velvety glandular leaves and brilliant golden-yellow daisy-like flower heads.",
        "Traditionally used for external wound healing, soothing muscle contusions, sprains, joint inflammation, and pacifying Vata-Kapha.",
        "Flowers, leaves, rhizomes",
        "Topical herbal salve, arnica-infused massage oil, compress of diluted tincture (strictly external intact skin).",
        "Never apply to open wounds or broken skin. Internal consumption is toxic without professional homeopathic micro-dilution.",
        "Ayurvedic & Herbal Pharmacopoeia; Traditional Western Herbal Medicine Monograph."
    ),
    (
        "BayLeaf",
        "Laurus nobilis (Cinnamomum tamala)",
        "Tejpatta, Bay Laurel, Sweet Bay, Tamalapatra",
        "Lauraceae",
        "An aromatic evergreen shrub with glossy leathery lancet-shaped leaves emitting an uplifting herbaceous balsamic fragrance.",
        "Deepana (ignites digestive agni), Pachana (clears metabolic ama), natural carminative, respiratory decongestion, balances Kapha-Vata.",
        "Dried mature leaves, essential leaf oil",
        "Churna (fine powder), aromatic warm tea infusion, classical culinary decoction with fresh ginger.",
        "Whole leaves should be strained before consuming dishes; very safe in standard culinary amounts.",
        "Ayurvedic Pharmacopoeia of India, Part I, Vol. I; Charaka Samhita Sutrasthana Ch. 27."
    ),
    (
        "BlackCohosh",
        "Actaea racemosa (Cimicifuga racemosa)",
        "Black Cohosh, Black Bugbane, Snakeroot",
        "Ranunculaceae",
        "A tall woodland perennial herb bearing feathery compound leaves and long graceful wands of creamy-white floral spikes.",
        "Supports women's hormonal harmony, eases menstrual cramps, provides menopause vasomotor relief, and calms Vata musculoskeletal tension.",
        "Dried knotted rhizomes and roots",
        "Root decoction (Kashaya), standardized herbal tinctures, powdered root capsules.",
        "Avoid during pregnancy and in patients with active liver disorders unless supervised by a physician.",
        "Commission E Monographs; Ayurvedic Integrative Botanical Compendium."
    ),
    (
        "Calendula",
        "Calendula officinalis",
        "Calendula, Pot Marigold, Zergul",
        "Asteraceae",
        "A cheerful aromatic annual herb with spatulate light green leaves and vibrant orange or yellow composite flower heads rich in carotenoids.",
        "Promotes rapid skin rejuvenation (Vranaropana), soothes dry eczema, accelerates minor wound healing, and cools aggravated Pitta.",
        "Petals, whole flowering heads, fresh leaves",
        "Solar-infused herbal oil, soothing calendula salve, mild floral tea compress.",
        "Generally very safe; avoid if known hypersensitivity to the Asteraceae/daisy family exists.",
        "Ayurvedic Pharmacopoeia; British Herbal Pharmacopoeia."
    ),
    (
        "Chamomile",
        "Matricaria chamomilla",
        "Babuna, German Chamomile, Camomile",
        "Asteraceae",
        "A delicate aromatic annual herb with finely dissected feathery leaves and daisy-like flower heads with a hollow conical yellow receptacle.",
        "Gentle nervine Rasayana (Medhya), promotes deep restful sleep (Nidrajanana), relaxes smooth muscle cramps, and harmonizes Pitta and Vata.",
        "Dried whole flower heads",
        "Warm floral water infusion (chamomile tea), gentle steam inhalation, soothing ocular compress.",
        "Avoid very large therapeutic doses during early pregnancy; use with caution if allergic to Asteraceae pollen.",
        "Ayurvedic Formulary of India; Bhavaprakasha Nighantu; German Commission E."
    ),
    (
        "Chives",
        "Allium schoenoprasum",
        "Chives, Wild Onion, Sookshma Palandu",
        "Amaryllidaceae",
        "A bulbous perennial herb forming dense clumping tufts of slender, hollow, cylindrical tubular green leaves with mild allium flavor.",
        "Gentle digestive kindle, mild diuretic, antimicrobial, supports healthy circulation, and stimulates poor appetite.",
        "Fresh hollow leaves and delicate scapes",
        "Freshly snipped leaf culinary additions, herbal infused vinegars, light warm broths.",
        "Safe and culinary; excessive consumption may provoke mild acid reflux in sensitive Pitta constitutions.",
        "Integrative Herbal Materia Medica; Classical Ayurvedic Nighantus."
    ),
    (
        "Comfrey",
        "Symphytum officinale",
        "Comfrey, Knitbone, Asthisamharaka-sadharana",
        "Boraginaceae",
        "A robust perennial herb with large hairy ovate leaves and bell-shaped drooping clusters of purple or creamy-white flowers.",
        "Accelerates bone and connective tissue healing (Asthisandhaniya), topical relief for sprains, bruises, and ligament strains.",
        "Leaves and root extract (external application only)",
        "Topical poultice, ointment, or warm herbal compress of bruised leaves.",
        "Strictly external use only. Contains pyrrolizidine alkaloids; never ingest internally or apply over deep open wounds.",
        "Herbal Pharmacopoeia Monograph; European Medicines Agency (EMA)."
    ),
    (
        "Dandelion",
        "Taraxacum officinale",
        "Dandelion, Simhadanti, Dugdhapheni",
        "Asteraceae",
        "A hardy perennial tap-rooted herb with deeply toothed basal rosette leaves and bright sunny yellow composite blossoms that turn to seed globes.",
        "Potent hepatic detoxifier (Yakrit-Pliha Shodhaka), natural potassium-sparing diuretic, mild cholagogue, clears deep seated Pitta toxins.",
        "Fresh leaves (diuretic action), dried roots (hepatic stimulant)",
        "Leaf tea infusion, roasted dandelion root decoction, fresh tender greens in diet.",
        "Avoid in acute gallbladder obstruction, bile duct blockage, or active intestinal occlusion.",
        "Ayurvedic Botanical Monograph; British Herbal Pharmacopoeia."
    ),
    (
        "Dill",
        "Anethum graveolens",
        "Shatapushpa, Dill, Sowa",
        "Apiaceae",
        "An aromatic annual herb with finely divided feathery foliage, hollow fluted stems, and broad umbels of tiny yellow flowers.",
        "Supreme carminative (Vatanulomana), relieves infantile colic, enhances breastmilk lactation (Stanyajanana), and relieves abdominal spasms.",
        "Feathery leaves, dried aromatic seeds/fruits",
        "Warm seed decoction (Kashaya), dill seed water (Arka), fresh leaf infusion in meals.",
        "Very safe for all age groups; protect sensitive skin from raw seed essential oil phototoxicity.",
        "Ayurvedic Pharmacopoeia of India, Part I, Vol. III; Charaka Samhita Sutrasthana Ch. 27."
    ),
    (
        "Elderberry",
        "Sambucus nigra",
        "European Elder, Black Elderberry, Sambuka",
        "Adoxaceae",
        "A deciduous multi-stemmed large shrub or small tree with pinnate leaflets, flat corymbs of creamy scented flowers, and drooping clusters of dark purple-black berries.",
        "Potent immune enhancer and antiviral protectant, relieves upper respiratory catarrh, fevers, and congestion, pacifies Kapha.",
        "Cooked ripe berries, dried elderflowers",
        "Cooked elderberry syrup with honey, hot elderflower blossom infusion (tea for sweating out fevers).",
        "Raw, uncooked berries, stems, and leaves contain cyanogenic glycosides and must never be consumed raw.",
        "Ayurvedic Pharmacopoeia Complementary Series; WHO Monographs on Selected Medicinal Plants."
    ),
    (
        "Eucalyptus",
        "Eucalyptus globulus",
        "Nilgiri, Eucalyptus, Tailaparna",
        "Myrtaceae",
        "A majestic tall evergreen tree with distinctive peeling bark, juvenile rounded blue-grey leaves, and mature pendulous falcate leaves rich in cineole.",
        "Powerful respiratory decongestant (Kaphahara, Shwasahara), antiseptic steam disinfectant, soothing muscle chest rub.",
        "Mature falcate leaves, pure distilled leaf oil",
        "Steam inhalation with crushed fresh leaves; Nilgiri taila chest and temple balm.",
        "Pure concentrated essential oil is toxic if swallowed undiluted; keep away from faces of infants and small children.",
        "Ayurvedic Pharmacopoeia of India, Part I, Vol. III; Dhanvantari Nighantu."
    ),
    (
        "Fennel",
        "Foeniculum vulgare",
        "Saunf, Mishreya, Madhurika, Sweet Fennel",
        "Apiaceae",
        "A graceful perennial herb with feathery thread-like green leaves, hollow glaucous stems, and golden-yellow terminal umbels of fragrant seeds.",
        "Supreme digestive harmonizer (Deepana, Pachana), relieves abdominal cramping, sweet breath freshener, cooling Pitta-Vata balancer.",
        "Aromatic feathery leaves, dried seed fruits",
        "Roasted seeds chewed after meals, warm fennel seed tea (Saunf phant), herbal syrup.",
        "Extremely gentle and safe for all ages; avoid high doses of concentrated essential oil during pregnancy.",
        "Ayurvedic Pharmacopoeia of India, Part I, Vol. I; Bhavaprakasha Nighantu."
    ),
    (
        "Ginseng",
        "Panax ginseng",
        "Asian Ginseng, Ren Shen, Divyaushadhi",
        "Araliaceae",
        "A perennial woodland herb with palmately compound leaves, small greenish-white flowers, red berries, and thick bifurcated fleshy aromatic roots.",
        "Celebrated adaptogenic Rasayana, elevates cellular energy, physical endurance, neuroendocrine resilience, and immunomodulation.",
        "Mature branched taproots, root extract",
        "Slow root decoction, root churna consumed with warm milk and ghee, standardized extract capsules.",
        "Avoid taking right before sleep due to energetic stimulation; use caution with severe hypertension.",
        "WHO Monographs on Medicinal Plants; Ayurvedic Adaptogenic Compendium."
    ),
    (
        "Jatamansi",
        "Nardostachys jatamansi",
        "Jatamansi, Spikenard, Indian Nard",
        "Caprifoliaceae",
        "A critically prized alpine perennial herb with thick woody aromatic rhizomes covered in reddish-brown fibrous leaf remnants.",
        "Revered Ayurvedic Medhya Rasayana (mind calmative), relieves chronic insomnia (Nidrajanana), anxiety, hysteria, and pacifies all three doshas.",
        "Aromatic fibrous rhizomes and roots",
        "Rhizome Churna (powder) with honey or ghee, Jatamansi taila scalp massage oil, warm decoction.",
        "Use sustainable cultivated sources; high doses may cause mild transient drowsiness or loose stools.",
        "Ayurvedic Pharmacopoeia of India, Part I, Vol. I; Charaka Samhita Sutrasthana Ch. 4."
    ),
    (
        "JohnsWort",
        "Hypericum perforatum",
        "St. John's Wort, Hypericum, Amber",
        "Hypericaceae",
        "An upright perennial herb with opposite oblong leaves bearing translucent glandular dots and vibrant 5-petaled yellow flowers with prominent stamens.",
        "Neuro-uplifting mood stabilizer, relieves mild depressive melancholy and nerve pain (neuralgia), clears sluggish liver stagnation.",
        "Bright yellow flowering tops, aerial leaves",
        "Standardized flowering top tea, red hypericin-infused topical oil for nerve injuries, tinctures.",
        "Strongly induces CYP3A4 liver enzymes; causes major drug interactions with antidepressants, birth control pills, and blood thinners.",
        "British Pharmacopoeia; European Union Herbal Monographs; Integrative Ayurvedic Compendium."
    ),
    (
        "LemonBalm",
        "Melissa officinalis",
        "Lemon Balm, Melissa, Bilwa-patrika sadharana",
        "Lamiaceae",
        "A bushy perennial herb with heart-shaped serrated leaves emitting a vibrant uplifting lemon aroma when touched, and small white flowers.",
        "Gentle nervine relaxant, relieves heart palpitations of nervous origin, carminative, antiviral, balances Pitta-Vata.",
        "Fragrant lemon-scented leaves, flowering tops",
        "Warm leaf tea infusion, calming evening bath soak, topical lip salve for cold sores.",
        "May mildly suppress thyroid hormone synthesis; use with care in confirmed clinical hypothyroidism.",
        "German Commission E; ESCOP Monographs; Ayurvedic Herbal Guidelines."
    ),
    (
        "Perilla",
        "Perilla frutescens",
        "Perilla, Shiso, Bhanjira",
        "Lamiaceae",
        "A fragrant annual herb with broad ovate serrated green or purplish leaves with distinct venation, and terminal floral spikes.",
        "Anti-allergic, relieves asthma and bronchial spasm (Kasahara), rich in omega-3 alpha-linolenic acid, eliminates Ama toxins.",
        "Fragrant leaves, whole seeds, cold-pressed seed oil",
        "Warm leaf decoction, culinary shiso tea, cold-pressed bhanjira seed oil in diet.",
        "Very well tolerated in culinary and therapeutic amounts; safe during daily consumption.",
        "Ayurvedic Regional Flora of the Himalayas; Traditional East Asian Herbal Pharmacopoeia."
    ),
    (
        "Rosemary",
        "Salvia rosmarinus (Rosmarinus officinalis)",
        "Rosemary, Rusmari, Dew of the Sea",
        "Lamiaceae",
        "An evergreen shrub with aromatic needle-like dark green leaves with white woolly undersides and pale blue or violet two-lipped blossoms.",
        "Supreme memory and cognitive stimulant (Smritivardhaka), anti-alopecia hair rinse, powerful carminative antioxidant, clears Kapha.",
        "Needle-like aromatic leaves, flowering branchlets",
        "Aromatic leaf tea, rosemary-infused coconut hair oil, culinary seasoning.",
        "Avoid large therapeutic doses of pure essential oil during pregnancy or in diagnosed epilepsy.",
        "Ayurvedic Integrative Materia Medica; British Herbal Pharmacopoeia."
    ),
    (
        "Saffron",
        "Crocus sativus",
        "Kesar, Kumkuma, Saffron, Rakta",
        "Iridaceae",
        "A bulbous perennial corm plant bearing violet flowers from which three vivid crimson thread-like stigmas protrude.",
        "Supreme Varnya (complexion beautifier), aphrodisiac (Vajikarana), mood elevator, heart tonic, balances all three doshas (Tridoshahara).",
        "Dried tri-lobed crimson stigmas",
        "Stigmas steeped in warm saffron milk, Kumkumadi taila facial oil, culinary gourmet elixir.",
        "Potent botanical; standard daily intake is 10-30 mg; excessive doses (>5g) can stimulate uterine contractions.",
        "Ayurvedic Pharmacopoeia of India, Part I, Vol. IV; Ashtanga Hridaya Sutrasthana."
    ),
    (
        "Sage",
        "Salvia officinalis",
        "Sage, Salvia, Gandhadrava",
        "Lamiaceae",
        "A woody sub-shrub with pebbled velvety grey-green leaves emitting a strong savory herbal scent, and whorls of purple-blue flowers.",
        "Throat astringent (Kanthya), anti-perspirant, reduces night sweats and hot flashes, improves memory and mental sharpness.",
        "Velvet grey-green leaves, flowering tops",
        "Warm sage tea gargle for sore throats, dried leaf powder, culinary spice.",
        "Avoid concentrated extracts or prolonged high doses during lactation (reduces milk flow) or pregnancy.",
        "Ayurvedic & European Herbal Pharmacopoeia; Commission E Monographs."
    ),
    (
        "Tarragon",
        "Artemisia dracunculus",
        "Tarragon, French Tarragon, Nagdona sadharana",
        "Asteraceae",
        "A perennial aromatic herb with smooth slender lanceolate bright green leaves with an anise-licorice aroma, and small greenish florets.",
        "Digestive fire kindle (Agnideepana), relieves intestinal gas, mild analgesic for toothaches, stimulates sluggish appetite.",
        "Glossy narrow aromatic leaves",
        "Fresh leaf culinary infusion, herbal vinegar extract, gentle leaf tea.",
        "Moderate culinary use is safe; avoid long-term concentrated essential oil therapy during pregnancy.",
        "Classical Herbal Materia Medica; Ayurvedic Integrative Flora."
    ),
    (
        "Thyme",
        "Thymus vulgaris",
        "Thyme, Garden Thyme, Ajwain-ka-patta sadharana",
        "Lamiaceae",
        "A low-growing woody sub-shrub with tiny elliptic grey-green leaves that release an invigorating thymol aroma when crushed.",
        "Powerful bronchospasmolytic and expectorant (Kaphahara, Shwasahara), natural antiseptic, relieves intestinal gas and microbes.",
        "Tiny fragrant leaves, flowering tips",
        "Warm thyme tea with raw honey, steam inhalation, culinary seasoning.",
        "Concentrated thymol essential oil must be diluted before any topical or oral application.",
        "Ayurvedic & Herbal Pharmacopoeia; WHO Monographs on Selected Medicinal Plants."
    ),
    (
        "Valerian",
        "Valeriana officinalis (Valeriana wallichii)",
        "Tagara, Valerian, Indian Valerian, Sugandhabala",
        "Caprifoliaceae",
        "A hardy perennial herb with pinnate basal leaves, umbel-like heads of tiny pinkish-white flowers, and pungent aromatic roots.",
        "Premier Ayurvedic sedative and muscle relaxant (Nidrajanana, Vedanasthapana), relieves chronic insomnia, pacifies aggravated Vata.",
        "Dried roots and rhizomes",
        "Root decoction, powdered root (Tagara Churna) taken before sleep with warm water, herbal tincture.",
        "May amplify the sedative effect of alcohol or central nervous system depressants; do not drive immediately after use.",
        "Ayurvedic Pharmacopoeia of India, Part I, Vol. I; Charaka Samhita Chikitsasthana."
    ),
    (
        "Vasaka",
        "Justicia adhatoda (Adhatoda vasica)",
        "Vasaka, Malabar Nut, Adulsa, Vasa",
        "Acanthaceae",
        "A dense evergreen shrub with broad lanceolate leaves, unpleasant scent when crushed, and spikes of white two-lipped flowers striped with purple.",
        "Renowned Ayurvedic respiratory restorative (Shwasahara, Kasahara, Raktapittahara), natural bronchodilator (vasicine), relieves chronic bronchitis and coughs.",
        "Fresh and dried leaves, roots, flowers",
        "Vasa Swarasa (fresh leaf juice) with raw honey; Vasavaleha (medicated herbal confection); Vasa Kashaya.",
        "Safe in recommended classical therapeutic doses; avoid high doses during early pregnancy due to mild uterine stimulating potential.",
        "Ayurvedic Pharmacopoeia of India, Part I, Vol. I; Charaka Samhita Chikitsasthana Ch. 18."
    ),
    (
        "Yarrow",
        "Achillea millefolium",
        "Yarrow, Milfoil, Biranjasipha, Gandana",
        "Asteraceae",
        "An erect perennial herb with finely divided feathery fern-like leaves and dense flat-topped corymbs of small white or pink flower heads.",
        "Supreme styptic and wound-healer (Raktastambhana, Vranaropana), diaphoretic for colds and fevers, improves venous circulation.",
        "Feathered leaves, dried flowering umbels",
        "Bruised leaf poultice for minor cuts, warm flowering tea for fevers, soothing sitz bath.",
        "Avoid during pregnancy due to uterine stimulating potential; monitor if allergic to Asteraceae/ragweed.",
        "Ayurvedic Pharmacopoeia of India, Part I, Vol. V; British Herbal Pharmacopoeia."
    )
]

def update_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    for p in NEW_PLANTS_MONOGRAPHS:
        c.execute("""
        INSERT OR REPLACE INTO ayurvedic_plants (
            plant_name, botanical_name, common_names, family, description,
            traditionally_documented_uses, plant_parts, traditional_preparation,
            precautions, reference_sources
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, p)

    # Link Vasaka in plants table
    c.execute("""
    UPDATE plants 
    SET ai_class_name = 'Vasaka', 
        image_url = '/sample-image/Vasaka/0',
        image_url_2 = '/sample-image/Vasaka/1',
        image_url_3 = '/sample-image/Vasaka/2'
    WHERE slug = 'vasaka'
    """)

    conn.commit()
    c.execute("SELECT COUNT(*) FROM ayurvedic_plants")
    count = c.fetchone()[0]
    conn.close()
    print(f"Successfully updated DB. Total monographs in ayurvedic_plants: {count}")

if __name__ == "__main__":
    update_db()
