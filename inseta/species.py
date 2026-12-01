"""Catálogo educativo. A ordem define os desbloqueios, não um ranking médico.

Os atributos e golpes são fictícios, criados exclusivamente para a Arena.
Cada descrição de risco aponta para uma fonte de saúde ou entomologia.
"""


def species(slug, name, scientific, kind, tone, category, risk, source, source_name, hp, attack, defense, skill):
    return dict(id=slug, name=name, scientific=scientific, kind=kind, tone=tone,
                category=category, risk=risk, source=source, source_name=source_name,
                hp=hp, attack=attack, defense=defense, skill=skill)


MOSQUITO_SOURCE = "https://www.ncbi.nlm.nih.gov/books/NBK620963/table/arthropods.tab2/?report=objectonly"
CHAGAS_SOURCE = "https://www.cdc.gov/dpdx/trypanosomiasisAmerican/index.html"
LONOMIA_SOURCE = "https://miniapps.saude.gov.br/animais-peconhentos/guia-de-vigilancia/informacoes-do-guia-de-vigilancia/guia-de-acidentes-por-lonomia-e-outras-lagartas"

SPECIES = (
    species("aedes-aegypti", "Mosquito-da-dengue", "Aedes aegypti", "mosquito", "teal", "Vetor de doenças",
            "Fêmeas infectadas podem transmitir dengue, Zika, chikungunya e febre amarela urbana.",
            MOSQUITO_SOURCE, "CDC · Yellow Book", 100, 23, 4, "Voo relâmpago"),
    species("solenopsis-invicta", "Formiga-de-fogo", "Solenopsis invicta", "ant", "rust", "Ferroada",
            "Suas ferroadas provocam ardência e podem desencadear reações alérgicas graves.",
            "https://australian.museum/learn/animals/insects/fire-ant/", "Australian Museum", 110, 20, 7, "Investida escarlate"),
    species("apis-mellifera", "Abelha-do-mel", "Apis mellifera", "bee", "gold", "Ferroada",
            "Ferroadas podem causar alergia grave. Muitas ferroadas também podem provocar envenenamento importante.",
            "https://ask.ifas.ufl.edu/publication/ig099", "Universidade da Flórida", 105, 22, 5, "Pulso da colmeia"),
    species("vespa-mandarinia", "Vespa-gigante-asiática", "Vespa mandarinia", "wasp", "gold", "Ferroada",
            "Defende o ninho com ferroadas venenosas; múltiplas ferroadas podem causar quadros graves.",
            "https://extension.usu.edu/planthealth/research/asian-giant-hornet", "Utah State University", 115, 23, 3, "Asas titânicas"),
    species("aedes-albopictus", "Mosquito-tigre-asiático", "Aedes albopictus", "mosquito", "slate", "Vetor de doenças",
            "Fêmeas infectadas podem transmitir vírus como os da dengue e da chikungunya.",
            MOSQUITO_SOURCE, "CDC · Yellow Book", 95, 25, 4, "Rajada listrada"),
    species("anopheles-gambiae", "Mosquito-da-malária", "Anopheles gambiae", "mosquito", "olive", "Vetor de doenças",
            "É um dos importantes vetores de parasitas causadores da malária na África.",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC6595505/", "Pesquisa · Journal of Medical Entomology", 100, 22, 5, "Voo noturno"),
    species("culex-quinquefasciatus", "Pernilongo-tropical", "Culex quinquefasciatus", "mosquito", "violet", "Vetor de doenças",
            "Pode transmitir agentes da filariose e do vírus do Nilo Ocidental, conforme a região.",
            MOSQUITO_SOURCE, "CDC · Yellow Book", 110, 19, 7, "Vento crepuscular"),
    species("triatoma-infestans", "Barbeiro", "Triatoma infestans", "bug", "rust", "Vetor de doenças",
            "Pode carregar o parasita da doença de Chagas, transmitido pelo contato com fezes infectadas.",
            CHAGAS_SOURCE, "CDC · Doença de Chagas", 115, 19, 7, "Armadura rubra"),
    species("rhodnius-prolixus", "Barbeiro-do-norte", "Rhodnius prolixus", "bug", "gold", "Vetor de doenças",
            "É um vetor do parasita da doença de Chagas. A contaminação pode ocorrer por fezes infectadas.",
            CHAGAS_SOURCE, "CDC · Doença de Chagas", 105, 23, 5, "Passo furtivo"),
    species("glossina-morsitans", "Mosca-tsé-tsé", "Glossina morsitans", "fly", "olive", "Vetor de doenças",
            "Pode transmitir tripanossomos associados à doença do sono em áreas da África subsaariana.",
            "https://www.who.int/news-room/fact-sheets/detail/trypanosomiasis-human-african-%28sleeping-sickness%29", "OMS", 100, 24, 4, "Mergulho veloz"),
    species("xenopsylla-cheopis", "Pulga-do-rato", "Xenopsylla cheopis", "flea", "rust", "Vetor de doenças",
            "É um importante vetor da bactéria da peste e também pode participar da transmissão do tifo murino.",
            "https://www.ecdc.europa.eu/en/infectious-disease-topics/related-public-health-topics/disease-vectors/facts/fleas-siphonaptera", "ECDC", 95, 25, 5, "Salto preciso"),
    species("pediculus-humanus", "Piolho-do-corpo", "Pediculus humanus", "louse", "slate", "Vetor de doenças",
            "A forma conhecida como piolho-do-corpo pode transmitir a bactéria causadora do tifo epidêmico.",
            "https://www.cdc.gov/typhus/hcp/clinical-overview/clinical-overview-of-epidemic-typhus.html", "CDC · Tifo epidêmico", 115, 18, 8, "Agarre persistente"),
    species("lutzomyia-longipalpis", "Mosquito-palha", "Lutzomyia longipalpis", "fly", "gold", "Vetor de doenças",
            "No Brasil, fêmeas infectadas transmitem Leishmania infantum, agente da leishmaniose visceral.",
            "https://www.ioc.fiocruz.br/noticias/inedito-cientistas-decodificam-genoma-completo-de-duas-especies-de-flebotomineos-vetores-de", "Instituto Oswaldo Cruz · Fiocruz", 95, 24, 5, "Brisa dourada"),
    species("tunga-penetrans", "Bicho-de-pé", "Tunga penetrans", "flea", "violet", "Parasitismo",
            "A fêmea penetra na pele e causa tungíase, com inflamação e risco de infecções secundárias.",
            "https://www.ecdc.europa.eu/en/infectious-disease-topics/related-public-health-topics/disease-vectors/facts/fleas-siphonaptera", "ECDC", 110, 20, 6, "Salto orbital"),
    species("paraponera-clavata", "Formiga-cabo-verde", "Paraponera clavata", "ant", "slate", "Ferroada",
            "Também chamada de formiga-bala, possui uma ferroada conhecida pela dor muito intensa.",
            "https://www.med.navy.mil/Portals/62/Documents/NMFA/NMCPHC/root/Field%20Activities/Pages/NEPMU6/Operational%20Support/Entomology/HARMFUL-ANIMALS-FIELD-GUIDE.pdf", "US Navy · Entomologia médica", 120, 21, 4, "Impacto da floresta"),
    species("myrmecia-pilosula", "Formiga-saltadora", "Myrmecia pilosula", "ant", "gold", "Ferroada",
            "Espécie australiana cuja ferroada pode provocar anafilaxia em pessoas alérgicas.",
            "https://www.healthdirect.gov.au/accidents-and-injuries/bites-and-stings/ant-stings-and-bites", "Healthdirect Australia", 100, 24, 5, "Salto do guardião"),
    species("vespula-germanica", "Vespa-alemã", "Vespula germanica", "wasp", "gold", "Ferroada",
            "Pode ferroar repetidamente ao defender o ninho; pessoas alérgicas podem ter reações graves.",
            "https://extension.psu.edu/german-yellowjackets", "Penn State Extension", 105, 23, 5, "Espiral dourada"),
    species("lonomia-obliqua", "Taturana-de-fogo", "Lonomia obliqua", "caterpillar", "olive", "Contato com toxinas",
            "O contato com as cerdas da lagarta pode causar alterações na coagulação e hemorragias graves.",
            LONOMIA_SOURCE, "Ministério da Saúde", 120, 18, 8, "Escudo de espinhos"),
    species("lonomia-achelous", "Taturana-do-norte", "Lonomia achelous", "caterpillar", "violet", "Contato com toxinas",
            "Na fase de lagarta, suas cerdas estão associadas a envenenamentos com manifestações hemorrágicas.",
            LONOMIA_SOURCE, "Ministério da Saúde", 115, 20, 7, "Onda da mata"),
    species("paederus-fuscipes", "Besouro-potó", "Paederus fuscipes", "beetle", "rust", "Contato com toxinas",
            "Ao ser esmagado contra a pele, pode liberar pederina e causar dermatite com bolhas.",
            "https://www.badankebijakan.kemkes.go.id/repositori/id/eprint/638/2/272%20LIT%20-%20ASSESMENT%20DALAM%20UPAYA%20PENANGGULANGAN%20KEJADIAN%20LUA_ocr%20cs.pdf", "Ministério da Saúde da Indonésia", 110, 22, 5, "Avanço carmesim"),
)

BY_ID = {item["id"]: item for item in SPECIES}
STARTER_COUNT = 3


def available_species(wins):
    return SPECIES[:min(len(SPECIES), STARTER_COUNT + wins)]
