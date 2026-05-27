"""
Seed the Firestore `activities` collection with the full RSC activity catalogue.

Usage (from the backend repo root):
    python tools/seed_activities.py

Requires GCP Application Default Credentials:
    gcloud auth application-default login

The script uses `set()` (not `create()`), so it is idempotent — safe to re-run.
All 1–5 source scores are normalised to 0.0–1.0 by dividing by 5.

Document schema
---------------
    name         str            English display name
    nameNl       str            Dutch name
    extra        str | None     Sub-variant label, e.g. "Shape", "Poetry", None for base activities
    category     str            Category slug (e.g. "team_sports") — see src/models/category.py
    icon         str | None     Flutter Material icon name (null if no good match)
    imageUrl     str | None     Reserved for future photos; null for now
    weights      dict[str, float]
        Keys (in taxonomy order):
            social, goal, energy_type, variety,
            intensity, strength, fitness, coordination, flexibility,
            contact, opponent, social_interaction, tactical, mental_calm
    environment  str            One of "indoor", "outdoor", "both"
    groupType    str            One of "solo", "partner", "group", "team"
    description  str            1–2 sentence English description
    descriptionNl str           Dutch translation of the description
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
from src.config import WEIGHT_KEYS
from src.firebase import get_app, get_db
from src.models.category import CategorySlug

load_dotenv()


def w(scores: list[int]) -> dict[str, float]:
    """Convert a list of 14 raw 1–5 scores to a normalised weights dict."""
    assert len(scores) == 14, f"Expected 14 scores, got {len(scores)}"
    return {k: round(v / 5, 2) for k, v in zip(WEIGHT_KEYS, scores)}


C = CategorySlug  # shorthand

# ---------------------------------------------------------------------------
# Activity catalogue
#
# Each entry: (doc_id, name_en, name_nl, extra, category_slug, icon,
#              scores[14], environment, group_type, description, description_nl)
#
# scores order: social, goal, energy_type, variety, intensity, strength,
#               fitness, coordination, flexibility, contact, opponent,
#               social_interaction, tactical, mental_calm
#
# Sources: Radboud Sports Centre internal taxonomy sheet.
# ---------------------------------------------------------------------------

ACTIVITIES: list[tuple[str, str, str, str | None, CategorySlug, str | None, list[int], str, str, str, str]] = [
    # -------------------------------------------------------------------------
    # Team sports
    # -------------------------------------------------------------------------
    ("basketball",        "Basketball",          "Basketbal",             None,                    C.team_sports, "sports_basketball",   [5,5,5,5,5,4,5,5,3,3,5,5,5,1],
     "indoor", "team",
     "Fast-paced team sport combining dribbling, passing and shooting. Sessions include drills and match play.",
     "Dynamische teamsport met dribbelen, passen en schieten. Sessies bestaan uit oefeningen en wedstrijdspel."),
    ("beach_handball",    "Beach Handball",      "Beachhandbal",          None,                    C.team_sports, "sports_handball",     [5,4,5,4,5,4,5,4,3,4,5,5,4,1],
     "outdoor", "team",
     "Handball played on sand, combining throws, dives and fast transitions. Played outdoors at the beach courts.",
     "Handbal op zand met worpen, duiken en snelle overgangen. Gespeeld op de buitenbanen."),
    ("beach_volleyball",  "Beach Volleyball",    "Beachvolleybal",        None,                    C.team_sports, "sports_volleyball",   [5,4,4,4,4,4,5,5,3,1,4,5,4,1],
     "outdoor", "team",
     "Volleyball on sand courts in teams of two or more. Focuses on serving, passing and teamwork in an outdoor setting.",
     "Volleybal op zandbanen in teams van twee of meer. Gericht op serveren, passen en samenwerking buiten."),
    ("floorball",         "Floorball",           "Floorball",             None,                    C.team_sports, "sports_hockey",       [5,4,5,5,5,3,5,5,3,3,5,5,5,1],
     "indoor", "team",
     "Indoor team sport played with lightweight sticks and a plastic ball. Combines speed, stick handling and team tactics.",
     "Indoor teamsport met lichte sticks en een plastic bal. Combineert snelheid, stickbehandeling en teamtactiek."),
    ("handball",          "Handball",            "Handbal",               None,                    C.team_sports, "sports_handball",     [5,5,5,5,5,4,5,5,3,5,5,5,5,1],
     "indoor", "team",
     "Indoor team sport with fast passing, physical play and powerful shots on goal. Combines speed, strength and coordination.",
     "Indoor teamsport met snel passen, fysiek spel en krachtige schoten op doel. Combineert snelheid, kracht en coördinatie."),
    ("hockey",            "Hockey",              "Hockey",                None,                    C.team_sports, "sports_hockey",       [5,5,5,5,5,4,5,5,3,4,5,5,5,1],
     "outdoor", "team",
     "Field hockey with stick skills, passing sequences and match play on the outdoor pitch.",
     "Veldhockey met stickvaardigheden, passcombinaties en wedstrijdspel op het buitenveld."),
    ("korfball",          "Korfball",            "Korfbal",               "M/F",                   C.team_sports, None,                  [5,4,4,4,4,3,5,4,3,3,5,5,5,1],
     "indoor", "team",
     "Mixed-gender team sport unique to the Netherlands. Combines passing, shooting and positional play in attack and defence zones.",
     "Gemengde teamsport uniek voor Nederland. Combineert passen, schieten en positiespel in aanvals- en verdedigingszones."),
    ("lacrosse",          "Lacrosse",            "Lacrosse",              None,                    C.team_sports, None,                  [5,5,5,5,5,4,5,5,3,4,5,5,5,1],
     "outdoor", "team",
     "Fast-paced field sport using a stick with a netted pocket to pass, catch and shoot. Combines running, stick skills and strategy.",
     "Snelle veldsport met een stick met net om te passen, vangen en schieten. Combineert hardlopen, stickvaardigheden en strategie."),
    ("rugby",             "Rugby",               "Rugby",                 None,                    C.team_sports, "sports_rugby_league", [5,5,5,5,5,5,5,4,3,5,5,5,5,1],
     "outdoor", "team",
     "Full-contact team sport with running, passing and tackling. Builds strength, endurance and teamwork on the outdoor pitch.",
     "Volledig contactteamsport met hardlopen, passen en tacklen. Bouwt kracht, uithoudingsvermogen en teamwork op het buitenveld."),
    ("softball",          "Softball",            "Softbal",               None,                    C.team_sports, "sports_baseball",     [5,4,3,4,4,3,4,4,3,2,5,5,5,1],
     "outdoor", "team",
     "Bat-and-ball team sport with pitching, hitting and fielding. Played outdoors with a focus on coordination and tactics.",
     "Slag-en-werpteamsport met pitchen, slaan en veldspel. Buiten gespeeld met nadruk op coördinatie en tactiek."),
    ("ultimate_frisbee",  "Ultimate Frisbee",    "Ultimate Frisbee",      None,                    C.team_sports, None,                  [5,4,4,5,5,3,5,5,3,2,5,5,5,1],
     "outdoor", "team",
     "Self-refereed team sport played with a flying disc. Combines sprinting, throwing accuracy and field strategy.",
     "Teamsport zonder scheidsrechter met een vliegende schijf. Combineert sprinten, werpnauwkeurigheid en veldstrategie."),
    ("volleyball",        "Volleyball",          "Volleybal",             None,                    C.team_sports, "sports_volleyball",   [5,4,4,4,4,3,5,5,3,1,4,5,5,1],
     "indoor", "team",
     "Indoor team sport with serving, setting, spiking and blocking. Sessions include technique drills and match play.",
     "Indoor teamsport met serveren, opzetten, smashen en blokkeren. Sessies bestaan uit techniektraining en wedstrijdspel."),
    ("water_polo",        "Water Polo",          "Waterpolo",             None,                    C.team_sports, "pool",                [5,5,5,5,5,5,5,5,3,5,5,5,5,1],
     "indoor", "team",
     "Team sport played in the pool combining swimming, passing and shooting. Demands endurance, treading water and tactical awareness.",
     "Teamsport in het zwembad met zwemmen, passen en schieten. Vereist uithoudingsvermogen, watertrappen en tactisch inzicht."),
    ("football",          "Football",            "Voetbal (veld)",        None,                    C.team_sports, "sports_soccer",       [5,5,5,5,5,4,5,5,3,4,5,5,5,1],
     "outdoor", "team",
     "Association football on the outdoor pitch. Training covers ball control, passing, tactics and match play.",
     "Voetbal op het buitenveld. Training omvat balcontrole, passen, tactiek en wedstrijdspel."),

    # -------------------------------------------------------------------------
    # Racket sports
    # -------------------------------------------------------------------------
    ("badminton",            "Badminton",        "Badminton",             None,                    C.racket_sports, "sports_tennis",   [3,3,4,3,3,2,4,4,3,1,5,3,4,1],
     "indoor", "partner",
     "Indoor racket sport with fast rallies and shuttle control. Suitable for all levels, from casual play to competitive training.",
     "Indoor racketsport met snelle rally's en shuttlecontrole. Geschikt voor alle niveaus, van recreatief tot competitietraining."),
    ("beach_tennis",         "Beach Tennis",     "Beachtennis",           None,                    C.racket_sports, "sports_tennis",   [3,3,4,4,4,3,4,4,3,1,5,4,3,1],
     "outdoor", "partner",
     "Racket sport played on a sand court with a depressurised ball. Combines tennis technique with a beach setting.",
     "Racketsport op een zandbaan met een drukarme bal. Combineert tennistechniek met een buitensetting."),
    ("dynamic_tennis",       "Dynamic Tennis",   "Dynamic tennis",        None,                    C.racket_sports, "sports_tennis",   [3,4,4,4,4,3,5,4,3,1,5,4,4,1],
     "indoor", "partner",
     "A faster-paced tennis variant designed for indoor courts. Emphasises quick reactions, rallies and match play.",
     "Een snellere tennisvariant voor indoorbanen. Benadrukt snelle reacties, rally's en wedstrijdspel."),
    ("pickleball",           "Pickleball",       "Pickleball",            None,                    C.racket_sports, "sports_tennis",   [4,2,3,3,3,2,4,4,2,1,5,4,4,1],
     "indoor", "partner",
     "Paddle sport on a small court with a perforated plastic ball. Easy to learn, social and suitable for all fitness levels.",
     "Paddlesport op een klein veld met een geperforeerde plastic bal. Makkelijk te leren, sociaal en geschikt voor alle fitnessniveaus."),
    # ("racket_event_outdoor", "Racket Event",     "Racket Event",          "Outdoor",               C.racket_sports, "sports_tennis",   [4,2,3,5,3,2,4,4,2,1,4,4,3,1]),
    # ("racket_event_indoor",  "Racket Event",     "Racket Event",          "Indoor",                C.racket_sports, "sports_tennis",   [4,2,3,5,3,2,4,4,2,1,4,4,3,1]),
    ("squash",               "Squash",           "Squash",                None,                    C.racket_sports, "sports_tennis",   [2,5,5,4,5,4,5,5,3,1,5,2,4,1],
     "indoor", "partner",
     "High-intensity racket sport played in an enclosed court. Builds agility, speed and cardiovascular fitness.",
     "Intensieve racketsport in een afgesloten baan. Bouwt behendigheid, snelheid en cardiovasculaire fitheid op."),
    ("table_tennis",         "Table Tennis",     "Tafeltennis",           None,                    C.racket_sports, "sports_tennis",   [3,3,4,4,3,2,4,5,3,1,5,3,4,1],
     "indoor", "partner",
     "Fast table sport demanding quick reflexes and spin control. Play casually or join structured training sessions.",
     "Snelle tafelsport die snelle reflexen en spin-controle vereist. Speel recreatief of doe mee aan gestructureerde trainingen."),
    ("tennis",               "Tennis",           "Tennis",                None,                    C.racket_sports, "sports_tennis",   [3,4,4,4,4,3,5,4,3,1,5,4,4,1],
     "both", "partner",
     "Classic racket sport with technique, rallies and match play. Available on both indoor and outdoor courts.",
     "Klassieke racketsport met techniek, rally's en wedstrijdspel. Beschikbaar op zowel indoor- als outdoorbanen."),

    # -------------------------------------------------------------------------
    # Combat sports
    # -------------------------------------------------------------------------
    ("aikido",                   "Aikido",          "Aikido",              None,           C.combat_sports, "sports_martial_arts", [3,2,3,4,3,3,3,4,4,4,2,3,3,3],
     "indoor", "partner",
     "Japanese martial art focused on redirecting an attacker's energy through throws and joint locks. Emphasises harmony and fluid movement.",
     "Japanse vechtkunst gericht op het omleiden van de energie van een aanvaller via worpen en klemmen. Benadrukt harmonie en vloeiende beweging."),
    ("bjj",                      "Brazilian Jiu-Jitsu","Braziliaans Jiu Jitsu", None,     C.combat_sports, "sports_martial_arts", [3,5,4,5,5,5,4,5,3,5,5,3,5,1],
     "indoor", "partner",
     "Ground-based grappling art focused on submissions, sweeps and positional control. Develops problem-solving through live sparring.",
     "Grondgevecht gericht op submissions, sweeps en positiecontrole. Ontwikkelt probleemoplossend vermogen door live sparring."),
    ("boxing",                   "Boxing",          "Boksen",              None,           C.combat_sports, "sports_mma",          [3,5,5,4,5,5,5,4,3,5,5,3,4,1],
     "indoor", "partner",
     "Striking art focused on punching technique, footwork and defensive skills. Builds power, speed and cardiovascular endurance.",
     "Slagkunst gericht op slagtechniek, voetenwerk en verdedigingsvaardigheden. Bouwt kracht, snelheid en uithoudingsvermogen op."),
    # ("boxing_women",             "Boxing",          "Boksen",              "Women",        C.combat_sports, "sports_mma",          [3,4,5,4,5,5,5,4,3,4,5,4,4,1]),
    ("fencing",                  "Fencing",         "Schermen",            None,           C.combat_sports, None,                  [3,5,5,4,4,3,4,5,3,2,5,2,5,2],
     "indoor", "partner",
     "Olympic combat sport with épée, foil or sabre. Develops quick decision-making, footwork and precision.",
     "Olympische vechtsport met degen, floret of sabel. Ontwikkelt snelle besluitvorming, voetenwerk en precisie."),
    ("jiu_jitsu",                "Jiu-Jitsu",       "Jiu Jitsu",           None,           C.combat_sports, "sports_martial_arts", [3,5,4,4,5,5,4,5,3,5,5,3,5,1],
     "indoor", "partner",
     "Traditional Japanese grappling and striking art. Covers throws, locks, strikes and self-defence techniques.",
     "Traditionele Japanse grijp- en slagkunst. Omvat worpen, klemmen, slagen en zelfverdedigingstechnieken."),
    ("judo",                     "Judo",            "Judo",                None,           C.combat_sports, "sports_martial_arts", [3,5,4,4,4,5,4,4,3,5,5,3,4,1],
     "indoor", "partner",
     "Olympic throwing and grappling art. Focuses on balance, leverage and controlled takedowns.",
     "Olympische werp- en grijpkunst. Gericht op balans, hefboomwerking en gecontroleerde worpen."),
    ("karate",                   "Karate",          "Karate",              None,           C.combat_sports, "sports_martial_arts", [3,4,4,4,4,4,4,4,3,4,4,3,4,2],
     "indoor", "partner",
     "Japanese striking art with kata, kumite and self-defence applications. Trains discipline, coordination and mental focus.",
     "Japanse slagkunst met kata, kumite en zelfverdedigingstoepassingen. Traint discipline, coördinatie en mentale focus."),
    ("kickboxing",               "Kickboxing",      "Kickboksen",          None,           C.combat_sports, "sports_mma",          [3,5,5,4,5,5,5,4,3,5,5,3,4,1],
     "indoor", "partner",
     "Striking art combining punches and kicks. Builds strength, speed and endurance through pad work and sparring.",
     "Slagkunst die stoten en trappen combineert. Bouwt kracht, snelheid en uithoudingsvermogen op via padwerk en sparring."),
    ("kickfit",                  "Kickfit",         "Kickfit",             None,           C.combat_sports, "sports_mma",          [4,2,5,3,5,4,5,4,3,3,2,4,2,1],
     "indoor", "group",
     "Cardio class inspired by kickboxing movements. High-energy workout with punches, kicks and combinations — no contact.",
     "Cardio-les geïnspireerd op kickboksbewegingen. Energieke workout met stoten, trappen en combinaties — geen contact."),
    ("krav_maga",                "Krav Maga",       "Krav Maga",           None,           C.combat_sports, "sports_martial_arts", [3,4,5,4,5,5,4,4,3,5,5,3,4,1],
     "indoor", "partner",
     "Practical self-defence system based on instinctive movements. Covers realistic scenarios and stress-tested techniques.",
     "Praktisch zelfverdedigingssysteem gebaseerd op instinctieve bewegingen. Behandelt realistische scenario's en stressgeteste technieken."),
    ("mma",                      "Mixed Martial Arts","Mixed Martial Arts", None,          C.combat_sports, "sports_mma",          [3,5,5,5,5,5,5,4,3,5,5,3,5,1],
     "indoor", "partner",
     "Mixed martial arts combining striking and grappling. Covers stand-up, clinch and ground fighting techniques.",
     "Mixed martial arts die slagtechnieken en grondgevecht combineert. Behandelt staand gevecht, clinch en grondtechnieken."),
    ("self_defence",             "Self-Defence",    "Zelfverdediging",     None,           C.combat_sports, "sports_martial_arts", [3,2,4,4,3,3,3,4,3,4,3,3,3,2],
     "indoor", "group",
     "Practical self-defence course covering awareness, boundary setting and physical techniques for common threat scenarios.",
     "Praktische zelfverdedigingscursus over bewustzijn, grenzen stellen en fysieke technieken voor veelvoorkomende dreigingssituaties."),
    # ("self_defence_empowerment", "Self-Defence",    "Zelfverdediging",     "Empowerment",  C.combat_sports, "sports_martial_arts", [3,2,4,4,3,3,3,4,3,3,2,3,3,2]),
    # ("self_defence_women",       "Self-Defence",    "Zelfverdediging",     "Women",        C.combat_sports, "sports_martial_arts", [3,2,4,4,3,3,3,4,3,4,3,3,3,2]),

    # -------------------------------------------------------------------------
    # Dance
    # -------------------------------------------------------------------------
    ("afro_dancehall",     "Afro Dancehall",      "Afro Dancehall",        None,           C.dance, "music_note", [4,1,3,5,4,2,4,4,4,1,1,4,1,2],
     "indoor", "group",
     "Energetic dance style blending African and Caribbean rhythms. Focuses on isolations, groove and self-expression.",
     "Energieke dansstijl die Afrikaanse en Caribische ritmes combineert. Gericht op isolaties, groove en zelfexpressie."),
    ("ballet_classical",   "Classical Ballet",    "Klassiek ballet",       None,           C.dance, "music_note", [3,2,2,3,4,3,3,5,5,1,1,3,2,2],
     "indoor", "group",
     "Classical ballet technique at the barre and centre. Builds posture, turnout, strength and musicality.",
     "Klassieke ballettechniek aan de barre en in het midden. Bouwt houding, uitdraai, kracht en musicaliteit op."),
    ("ballet_contemporary","Contemporary Ballet", "Contemporary ballet",   None,           C.dance, "music_note", [3,1,2,4,3,3,3,5,5,1,1,3,2,3],
     "indoor", "group",
     "Fuses classical ballet with modern movement vocabulary. Explores fluid transitions, floor work and artistic expression.",
     "Combineert klassiek ballet met modern bewegingsvocabulaire. Verkent vloeiende overgangen, vloerwerk en artistieke expressie."),
    ("burlesque",          "Burlesque",           "Burlesque",             None,           C.dance, "music_note", [3,1,2,5,3,2,3,4,5,1,1,3,1,3],
     "indoor", "group",
     "Theatrical dance form celebrating confidence and showmanship. Combines choreography, character work and stage presence.",
     "Theatrale dansvorm die zelfvertrouwen en showmanship viert. Combineert choreografie, karakterwerk en podiumuitstraling."),
    ("contemporary_acro",  "Contemporary Acro",   "Contemporary acro",     None,           C.dance, "music_note", [3,1,3,5,4,4,4,5,5,1,1,3,2,3],
     "indoor", "group",
     "Blends contemporary dance with acrobatic elements like lifts, rolls and inversions. Requires strength and flexibility.",
     "Combineert hedendaagse dans met acrobatische elementen zoals liften, rollen en inversies. Vereist kracht en flexibiliteit."),
    ("hip_hop",            "Hip-Hop",             "Hiphop",                None,           C.dance, "music_note", [4,1,3,5,4,2,4,5,4,1,1,4,2,2],
     "indoor", "group",
     "Urban dance style with grooves, isolations and choreography set to hip-hop music. Open to all experience levels.",
     "Stedelijke dansstijl met grooves, isolaties en choreografie op hiphopmuziek. Open voor alle ervaringsniveaus."),
    ("hofdansen",          "Court Dance",         "Hofdansen",             None,           C.dance, "music_note", [4,1,2,4,2,1,2,4,4,1,1,4,1,3],
     "indoor", "group",
     "Historical court dances from the Renaissance and Baroque periods. Learn elegant partner formations and period-appropriate etiquette.",
     "Historische hofdansen uit de renaissance en barok. Leer elegante partnerformaties en tijdgebonden etiquette."),
    ("jazz_dance",         "Jazz Dance",          "Jazzdance",             None,           C.dance, "music_note", [4,2,3,4,4,2,4,5,4,1,1,4,1,2],
     "indoor", "group",
     "Dynamic dance style combining technique, rhythmic precision and expressive choreography. Draws from Broadway and contemporary jazz.",
     "Dynamische dansstijl die techniek, ritmische precisie en expressieve choreografie combineert. Geïnspireerd op Broadway en hedendaagse jazz."),
    ("latin_mix",          "Latin Mix",           "Latin mix",             None,           C.dance, "music_note", [4,1,3,4,3,2,3,4,4,1,1,4,1,2],
     "indoor", "group",
     "Social dance class mixing salsa, bachata, merengue and other Latin styles. Focuses on rhythm, partner connection and fun.",
     "Sociale dansles met een mix van salsa, bachata, merengue en andere Latijns-Amerikaanse stijlen. Gericht op ritme, partnerconnectie en plezier."),
    ("modern_dance",       "Modern Dance",        "Moderne dans",          None,           C.dance, "music_note", [4,2,3,4,4,2,4,5,4,1,1,4,1,2],
     "indoor", "group",
     "Expressive dance form exploring weight, space and dynamics. Develops body awareness, improvisation and choreographic range.",
     "Expressieve dansvorm die gewicht, ruimte en dynamiek verkent. Ontwikkelt lichaamsbewustzijn, improvisatie en choreografisch bereik."),
    ("pole_dancing",       "Pole Dancing",        "Paaldansen",            None,           C.dance, "music_note", [3,2,4,5,4,4,3,5,5,1,1,3,2,2],
     "indoor", "group",
     "Combines dance and acrobatics on a vertical pole. Builds upper-body strength, flexibility and creative expression.",
     "Combineert dans en acrobatiek aan een verticale paal. Bouwt bovenlichaamskracht, flexibiliteit en creatieve expressie op."),

    # -------------------------------------------------------------------------
    # Fitness & strength
    # -------------------------------------------------------------------------
    ("barbell_workout",              "Barbell Workout",   "Barbell workout",        None,             C.fitness_strength, "fitness_center", [2,3,3,2,4,5,3,3,2,1,1,2,2,1],
     "indoor", "group",
     "Structured group class using a loaded barbell for compound lifts. Focuses on technique, progressive loading and full-body strength.",
     "Gestructureerde groepsles met een beladen halter voor samengestelde oefeningen. Gericht op techniek, progressieve belasting en kracht."),
    ("barre_workout",                "Barre Workout",     "Barre workout",          None,             C.fitness_strength, "fitness_center", [3,1,2,3,3,3,3,4,5,1,1,3,2,3],
     "indoor", "group",
     "Low-impact class blending ballet barre positions, pilates and light weights. Targets core stability, posture and muscle tone.",
     "Low-impact les die balletbarre-posities, pilates en lichte gewichten combineert. Gericht op core-stabiliteit, houding en spiertoning."),
    ("body_workout",                 "Body Workout",      "Body workout",           None,             C.fitness_strength, "fitness_center", [3,1,2,3,3,3,3,3,3,1,1,3,2,2],
     "indoor", "group",
     "Full-body group class with bodyweight and light equipment exercises. Accessible intensity suitable for all fitness levels.",
     "Full-body groepsles met lichaamseigen gewicht en licht materiaal. Toegankelijke intensiteit geschikt voor alle fitnessniveaus."),
    # ("body_workout_basic",           "Body Workout",      "Body workout",           "Basic",          C.fitness_strength, "fitness_center", [3,1,2,3,3,3,3,3,3,1,1,3,2,2]),
    # ("body_workout_shape",           "Body Workout",      "Body workout",           "Shape",          C.fitness_strength, "fitness_center", [3,2,3,3,4,4,4,3,3,1,1,3,2,2]),
    ("bom",                          "BOM",               "BOM",                    None,             C.fitness_strength, "fitness_center", [3,1,2,3,3,2,3,3,4,1,1,3,2,3],
     "indoor", "group",
     "Balance, core and mobility-focused group class. Combines stability exercises with controlled movements for functional fitness.",
     "Balans-, core- en mobiliteitsgerichte groepsles. Combineert stabiliteitsoefeningen met gecontroleerde bewegingen voor functionele fitness."),
    ("bosu",                         "Bosu",              "Bosu",                   None,             C.fitness_strength, "fitness_center", [3,1,2,4,3,3,3,5,4,1,1,3,2,3],
     "indoor", "group",
     "Group class on the BOSU balance trainer. Improves stability, coordination and core engagement through dynamic exercises.",
     "Groepsles op de BOSU-balanstrainer. Verbetert stabiliteit, coördinatie en core-activering door dynamische oefeningen."),
    ("fitness",                      "Fitness / Gym",     "Fitness",                None,             C.fitness_strength, "fitness_center", [2,2,2,3,3,4,3,3,2,1,1,2,2,2],
     "indoor", "solo",
     "Open gym access with cardio machines, free weights and strength equipment. Train at your own pace on your own schedule.",
     "Vrije toegang tot de sportschool met cardioapparaten, vrije gewichten en krachtapparatuur. Train op je eigen tempo en schema."),
    # ("fitness_workshop_glute",       "Fitness Workshop",  "Fitness Workshop",       "Glute Training", C.fitness_strength, "fitness_center", [2,2,2,3,3,4,3,3,3,1,1,2,2,2]),
    # ("fitness_workshop_handstand",   "Fitness Workshop",  "Fitness Workshop",       "Handstand",      C.fitness_strength, "fitness_center", [2,2,3,5,3,4,2,5,4,1,1,2,2,2]),
    # ("fitness_workshop_pullup",      "Fitness Workshop",  "Fitness Workshop",       "Pull-up",        C.fitness_strength, "fitness_center", [2,3,4,3,4,5,3,3,2,1,1,2,2,1]),
    # ("fitness_workshop_weightlifting","Fitness Workshop", "Fitness Workshop",       "Weightlifting",  C.fitness_strength, "fitness_center", [2,3,4,3,4,5,3,3,2,1,1,2,2,1]),
    ("gymles",                       "Gym Class",         "Gymles",                 None,             C.fitness_strength, "fitness_center", [4,1,3,4,4,3,4,4,4,1,1,4,2,2],
     "indoor", "group",
     "Varied group fitness class with a mix of cardio, strength and coordination exercises. Different format each session.",
     "Gevarieerde groepsfitnessles met een mix van cardio, kracht en coördinatieoefeningen. Elk sessie een ander format."),
    ("hyrox",                        "Hyrox",             "Hyrox",                  None,             C.fitness_strength, "fitness_center", [3,5,3,5,5,5,5,4,2,1,1,3,3,1],
     "indoor", "group",
     "Functional fitness competition format combining running with workout stations. Trains endurance, strength and mental grit.",
     "Functioneel fitness-competitieformat dat hardlopen combineert met workout-stations. Traint uithoudingsvermogen, kracht en mentale weerbaarheid."),
    ("kracht_sport",                 "Strength Training", "Krachttraining",         None,             C.fitness_strength, "fitness_center", [2,3,3,2,4,5,3,2,2,1,1,2,2,1],
     "indoor", "solo",
     "Guided strength training focused on barbell and dumbbell exercises. Covers programming, technique and progressive overload.",
     "Begeleide krachttraining gericht op halter- en dumbbell-oefeningen. Behandelt programmering, techniek en progressieve overbelasting."),
    # ("kracht_sport_ond",             "Strength Support",  "Kracht sportondersteunend", None,          C.fitness_strength, "fitness_center", [2,2,3,3,4,4,3,3,2,1,1,2,2,2]),
    # ("kracht_tech_lower",            "Strength Tech: Lower","Kracht techniek Onderlijf","Lower Body", C.fitness_strength, "fitness_center", [2,2,3,2,4,5,3,2,2,1,1,2,2,2]),
    # ("kracht_tech_upper",            "Strength Tech: Upper","Kracht techniek Bovenlijf","Upper Body", C.fitness_strength, "fitness_center", [2,2,4,2,4,5,2,2,2,1,1,2,2,2]),
    ("mom_fit",                      "Mom Fit",           "Mom Fit",                None,             C.fitness_strength, "fitness_center", [4,1,2,3,3,3,3,3,3,1,1,4,1,3],
     "indoor", "group",
     "Post-pregnancy fitness class designed for new mothers. Rebuilds core strength, pelvic floor control and overall fitness.",
     "Fitnessles na de zwangerschap voor jonge moeders. Herstelt core-kracht, bekkenbodemcontrole en algehele fitheid."),
    ("weightlifting",                "Weightlifting",     "Gewichtheffen",          None,             C.fitness_strength, "fitness_center", [1,5,5,2,5,5,3,3,2,1,1,1,3,1],
     "indoor", "solo",
     "Olympic weightlifting: snatch and clean & jerk. Technical coaching on explosive lifts with progressive loading.",
     "Olympisch gewichtheffen: snatch en clean & jerk. Technische coaching op explosieve liften met progressieve belasting."),

    # -------------------------------------------------------------------------
    # Group cardio classes
    # -------------------------------------------------------------------------
    ("body_workout_cardio", "Body Workout",       "Body workout",           "Cardio",       C.group_cardio, "fitness_center",  [3,1,2,3,4,2,5,3,3,1,1,3,2,2],
     "indoor", "group",
     "Cardio-focused body workout class with higher tempo exercises. Elevates heart rate through continuous movement circuits.",
     "Cardiogerichte body workout-les met hogere tempo-oefeningen. Verhoogt de hartslag door doorlopende bewegingscircuits."),
    ("dance_workout",       "Dance Workout",      "Dance workout",          None,           C.group_cardio, "fitness_center",  [4,1,3,5,4,2,5,4,4,1,1,4,2,2],
     "indoor", "group",
     "High-energy dance fitness class set to upbeat music. Combines simple choreography with cardio intervals.",
     "Energieke dance-fitnessles op vrolijke muziek. Combineert eenvoudige choreografie met cardio-intervallen."),
    # ("dance_workout_60",    "Dance Workout 60+",  "Dance workout 60+",      None,           C.group_cardio, "fitness_center",  [4,1,2,4,3,2,4,3,4,1,1,4,2,3]),
    ("hiit",                "HIIT",               "High Intensity Interval", None,          C.group_cardio, "fitness_center",  [3,2,5,4,5,4,5,3,2,1,1,3,2,1],
     "indoor", "group",
     "High Intensity Interval Training alternating short all-out bursts with recovery periods. Maximises calorie burn and cardiovascular fitness.",
     "High Intensity Interval Training afwisselend korte maximale inspanning met herstelmomenten. Maximaliseert calorieverbranding en cardiovasculaire fitheid."),
    ("solo_spinning",       "Solo Spinning",      "Solo spinning",          None,           C.group_cardio, "directions_bike", [1,1,2,2,4,2,5,2,1,1,1,1,1,2],
     "indoor", "solo",
     "Individual indoor cycling session at your own pace. Use the spinning bikes for a self-guided cardio workout.",
     "Individuele indoor cycling-sessie op je eigen tempo. Gebruik de spinningfietsen voor een zelfgestuurde cardioworkout."),
    ("spinning",            "Spinning",           "Spinning",               None,           C.group_cardio, "directions_bike", [3,2,1,2,4,2,5,3,2,1,1,3,2,2],
     "indoor", "group",
     "Instructor-led indoor cycling class with interval training, hill climbs and sprints. Motivating group energy and music.",
     "Door een instructeur begeleide indoor cycling-les met intervaltraining, klimmen en sprinten. Motiverende groepsenergie en muziek."),
    ("steps",               "Step Class",         "Steps",                  None,           C.group_cardio, "fitness_center",  [4,1,3,4,4,2,4,4,3,1,1,4,1,2],
     "indoor", "group",
     "Step aerobics class with rhythmic routines on a raised platform. Builds coordination, lower-body strength and cardiovascular fitness.",
     "Step-aerobicsles met ritmische routines op een verhoogd platform. Bouwt coördinatie, onderlichaamskracht en cardiovasculaire fitheid op."),
    ("trenduur_combat",     "Trend Hour",         "Trenduur Combat & Shape","Combat & Shape",C.group_cardio,"fitness_center",  [4,1,4,4,4,3,4,4,3,2,1,4,2,2],
     "indoor", "group",
     "Rotating trend class combining combat-inspired drills with body-shaping exercises. Format varies each period.",
     "Wisselende trendles die gevechtsgeïnspireerde oefeningen combineert met bodyshapenworkouts. Format wisselt per periode."),
    ("xgo",                 "X-GO Workout",       "X-GO workout",           None,           C.group_cardio, "fitness_center",  [3,2,4,4,5,4,5,4,3,1,1,3,1,1],
     "indoor", "group",
     "High-intensity functional training class with varied exercises. Pushes cardiovascular limits through timed circuits.",
     "Hoog-intensieve functionele trainingsles met gevarieerde oefeningen. Verlegt cardiovasculaire grenzen door getimede circuits."),

    # -------------------------------------------------------------------------
    # Mind & body
    # -------------------------------------------------------------------------
    ("balance_energy",         "Balance Your Energy",    "Balance your energy",   None,              C.mind_body, "self_improvement", [2,1,1,3,2,1,2,2,4,1,1,2,1,5],
     "indoor", "group",
     "Gentle movement session combining stretching, breathing and energy-balancing exercises. Suitable for stress relief and recovery.",
     "Zachte bewegingssessie die stretching, ademhaling en energiebalancerende oefeningen combineert. Geschikt voor stressverlichting en herstel."),
    ("breathwork",             "Breathwork",             "Breathwork",            "Breathing Break",  C.mind_body, "self_improvement", [2,1,1,2,1,1,1,2,3,1,1,2,1,5],
     "indoor", "group",
     "Guided breathing session exploring techniques for relaxation, focus and stress regulation. No physical exertion required.",
     "Begeleide ademhalingssessie met technieken voor ontspanning, focus en stressregulatie. Geen fysieke inspanning vereist."),
    ("fitness_workshop_mobility","Fitness Workshop",     "Fitness Workshop",      "Mobility",         C.mind_body, "fitness_center",   [2,1,1,4,2,1,2,3,5,1,1,2,1,4],
     "indoor", "group",
     "Workshop focused on joint mobility, movement quality and injury prevention. Hands-on corrections and take-home routines.",
     "Workshop gericht op gewrichtsmobiliteit, bewegingskwaliteit en blessurepreventie. Praktische correcties en oefeningen voor thuis."),
    ("meditation",             "Meditation",             "Meditatie",             None,              C.mind_body, "self_improvement", [1,1,1,2,1,1,1,2,2,1,1,1,1,5],
     "indoor", "solo",
     "Guided meditation session cultivating mindfulness, focus and inner calm. Suitable for beginners and experienced practitioners.",
     "Begeleide meditatiesessie gericht op mindfulness, focus en innerlijke rust. Geschikt voor beginners en ervaren beoefenaars."),
    ("mindfulness",            "Mindfulness",            "Mindfulness",           None,              C.mind_body, "self_improvement", [1,1,1,2,1,1,1,2,2,1,1,1,1,5],
     "indoor", "group",
     "Group mindfulness practice with body scans, breathing exercises and present-moment awareness techniques.",
     "Groepsmindfulnessoefening met bodyscans, ademhalingsoefeningen en technieken voor bewustzijn in het moment."),
    ("mobility",               "Mobility",               "Mobility",              "30-Minute Break",  C.mind_body, "self_improvement", [2,1,1,3,2,1,1,3,5,1,1,2,1,4],
     "indoor", "group",
     "Short mobility session targeting joint range of motion and tissue flexibility. Ideal as a recovery break between study sessions.",
     "Korte mobiliteitssessie gericht op gewrichtsbeweeglijkheid en weefselmobiliteit. Ideaal als herstelpauze tussen studiesessies."),
    ("move_mindset",           "Move Your Mindset",      "Move your mindset",     None,              C.mind_body, "self_improvement", [2,1,1,3,1,1,1,2,2,1,1,2,1,5],
     "indoor", "group",
     "Combines gentle movement with mental coaching techniques. Explores the connection between physical activity and mental wellbeing.",
     "Combineert zachte beweging met mentale coachingtechnieken. Verkent de verbinding tussen fysieke activiteit en mentaal welzijn."),
    ("pilates_basic",          "Pilates",                "Pilates basis",         "Basic",            C.mind_body, "self_improvement", [2,1,1,3,2,2,2,3,5,1,1,2,2,4],
     "indoor", "group",
     "Foundation pilates class covering core principles: breathing, alignment, centering and controlled movement. No experience needed.",
     "Basispilatesles over kernprincipes: ademhaling, uitlijning, centrering en gecontroleerde beweging. Geen ervaring nodig."),
    ("pilates_advanced",       "Pilates (Advanced)",     "Pilates licht-gevorderd","(Light-)Advanced",C.mind_body, "self_improvement", [3,1,1,3,3,3,2,4,5,1,1,3,1,4],
     "indoor", "group",
     "Intermediate-to-advanced pilates with more complex sequences and deeper core engagement. Some pilates experience recommended.",
     "Halfgevorderde tot gevorderde pilates met complexere reeksen en diepere core-activering. Enige pilateservaring aanbevolen."),
    ("stretch_class",          "Stretch Class",          "Stretch Class",         None,              C.mind_body, "self_improvement", [3,1,1,3,2,1,1,3,5,1,1,3,1,4],
     "indoor", "group",
     "Guided group stretching session targeting major muscle groups. Improves flexibility, reduces tension and aids recovery.",
     "Begeleide groepstretchsessie gericht op grote spiergroepen. Verbetert flexibiliteit, vermindert spanning en bevordert herstel."),
    ("tai_chi",                "Tai Chi Chuan",          "Tai Chi Chuan",         None,              C.mind_body, "self_improvement", [2,1,1,4,2,2,2,4,4,1,1,2,2,5],
     "indoor", "group",
     "Slow, flowing Chinese martial art practiced for health and meditation. Develops balance, coordination and deep breathing.",
     "Langzame, vloeiende Chinese vechtkunst beoefend voor gezondheid en meditatie. Ontwikkelt balans, coördinatie en diepe ademhaling."),
    ("trenduur_flow",          "Trend Hour",             "Trenduur Flow & Shape", "Flow & Shape",     C.mind_body, "self_improvement", [4,1,2,4,3,2,3,4,4,1,1,4,1,3],
     "indoor", "group",
     "Rotating trend class combining flow-based movements with body-shaping exercises. Format varies each period.",
     "Wisselende trendles die flow-gebaseerde bewegingen combineert met bodyshapenworkouts. Format wisselt per periode."),
    ("your_inner_journey",     "Your Inner Journey",     "Your inner journey",    None,              C.mind_body, "self_improvement", [1,1,1,3,1,1,1,2,3,1,1,2,1,5],
     "indoor", "solo",
     "Introspective session combining gentle movement, journaling prompts and guided reflection for personal growth.",
     "Introspectieve sessie die zachte beweging, schrijfaanleidingen en begeleide reflectie combineert voor persoonlijke groei."),
    ("yoga_ashtanga",          "Ashtanga Yoga",          "Yoga Ashtanga",         None,              C.mind_body, "self_improvement", [2,2,2,3,4,3,3,4,5,1,1,2,1,4],
     "indoor", "group",
     "Dynamic, physically demanding yoga style following a fixed sequence of postures linked by breath. Builds heat, strength and flexibility.",
     "Dynamische, fysiek veeleisende yogastijl met een vaste reeks houdingen verbonden door ademhaling. Bouwt warmte, kracht en flexibiliteit op."),
    ("yoga_break",             "Yoga Break",             "Yoga Break",            None,              C.mind_body, "self_improvement", [2,1,1,2,1,1,1,2,3,1,1,2,1,5],
     "indoor", "group",
     "Short yoga session designed as a break from studying. Gentle poses and breathing to relieve tension and restore focus.",
     "Korte yogasessie als pauze van het studeren. Zachte houdingen en ademhaling om spanning te verlichten en focus te herstellen."),
    ("yoga_hatha",             "Hatha Yoga",             "Yoga Hatha",            None,              C.mind_body, "self_improvement", [1,1,1,3,2,2,2,3,5,1,1,2,1,5],
     "indoor", "group",
     "Traditional yoga combining held postures, breathing exercises and relaxation. Accessible pace suitable for all levels.",
     "Traditionele yoga met aangehouden houdingen, ademhalingsoefeningen en ontspanning. Toegankelijk tempo geschikt voor alle niveaus."),
    ("yoga_kundalini",         "Kundalini Yoga",         "Yoga Kundalini",        None,              C.mind_body, "self_improvement", [2,1,1,4,2,1,1,3,4,1,1,2,1,5],
     "indoor", "group",
     "Yoga style combining postures, dynamic breathing, mantra and meditation. Aims to awaken energy and expand awareness.",
     "Yogastijl die houdingen, dynamische ademhaling, mantra en meditatie combineert. Gericht op het opwekken van energie en verruimen van bewustzijn."),
    ("yoga_vinyasa",           "Vinyasa Yoga",           "Yoga Vinyasa",          None,              C.mind_body, "self_improvement", [2,1,2,4,3,2,3,4,5,1,1,2,1,5],
     "indoor", "group",
     "Flow-based yoga linking breath to movement through creative sequences. Moderate intensity with room for personal expression.",
     "Flow-gebaseerde yoga die ademhaling koppelt aan beweging door creatieve reeksen. Matige intensiteit met ruimte voor persoonlijke expressie."),
    ("yoga_yin",               "Yin Yoga",               "Yoga Yin",              None,              C.mind_body, "self_improvement", [1,1,1,2,1,1,1,2,5,1,1,1,1,5],
     "indoor", "group",
     "Slow-paced yoga holding passive floor poses for several minutes. Targets deep connective tissue and promotes stillness.",
     "Langzame yoga met passieve vloerhoudingen die enkele minuten worden aangehouden. Richt zich op diep bindweefsel en bevordert stilte."),

    # -------------------------------------------------------------------------
    # Individual sports
    # -------------------------------------------------------------------------
    ("athletics",     "Athletics / Running", "Hardlopen",          None,  C.individual_sports, "directions_run", [1,3,1,2,4,2,5,3,2,1,1,2,2,2],
     "outdoor", "solo",
     "Track and field running sessions covering sprints, distance and interval training. Held at the outdoor athletics track.",
     "Hardloopsessies op de atletiekbaan met sprints, duurloop en intervaltraining. Gehouden op de buitenatletiekbaan."),
    ("chess",         "Chess",               "Schaken",            None,  C.individual_sports, None,             [2,5,1,4,1,1,1,2,1,1,5,2,5,4],
     "indoor", "solo",
     "Strategic board game combining pattern recognition, calculation and long-term planning. Sessions include lessons and competitive play.",
     "Strategisch bordspel dat patroonherkenning, berekening en langetermijnplanning combineert. Sessies bestaan uit lessen en competitiespel."),
    ("run_training",  "Running Training",    "Looptraining",       None,  C.individual_sports, "directions_run", [2,3,1,3,4,2,5,3,2,1,1,3,2,2],
     "outdoor", "group",
     "Structured outdoor running sessions with interval, tempo and endurance workouts. Guided by a trainer for technique and pacing.",
     "Gestructureerde buitenloopsessies met interval-, tempo- en duurtrainingen. Begeleid door een trainer voor techniek en tempo."),
    ("skating",       "Ice Skating",         "Schaatsen",          None,  C.individual_sports, None,             [2,3,3,3,4,3,5,4,3,1,1,2,3,2],
     "indoor", "solo",
     "Ice skating sessions covering basic technique, balance and gliding. Available at the indoor ice rink.",
     "Schaatssessies over basistechniek, balans en glijden. Beschikbaar op de indoorschaatsbaan."),
    ("swimming",      "Swimming",            "Zwemmen",            None,  C.individual_sports, "pool",           [1,3,2,3,4,3,5,4,3,1,1,2,2,2],
     "indoor", "solo",
     "Lap swimming in the indoor pool. Improve your stroke technique, endurance and speed at your own pace.",
     "Baanzwemmen in het binnenzwembad. Verbeter je slagtechniek, uithoudingsvermogen en snelheid op je eigen tempo."),
    ("trampolining",  "Trampoline Gymnastics","Turnen Trampoline", None,  C.individual_sports, None,             [2,2,5,3,4,3,3,5,4,1,1,2,2,2],
     "indoor", "solo",
     "Trampoline gymnastics covering jumps, rotations and body control. Develops explosive power, coordination and spatial awareness.",
     "Trampolinegymnastiek met sprongen, rotaties en lichaamsbeheersing. Ontwikkelt explosieve kracht, coördinatie en ruimtelijk bewustzijn."),
    ("triathlon",     "Triathlon",           "Triathlon",          None,  C.individual_sports, "directions_run", [1,4,2,5,5,3,5,4,3,1,1,2,4,2],
     "both", "solo",
     "Multi-discipline endurance sport combining swimming, cycling and running. Training covers all three disciplines and transitions.",
     "Multidisciplinaire duursport die zwemmen, fietsen en hardlopen combineert. Training behandelt alle drie disciplines en wisselingen."),

    # -------------------------------------------------------------------------
    # Outdoor & adventure
    # -------------------------------------------------------------------------
    ("bootcamp",                  "Bootcamp",         "Bootcamp",          None,                    C.outdoor_adventure, "fitness_center", [4,2,3,5,5,4,5,4,3,2,1,4,3,2],
     "outdoor", "group",
     "Outdoor group training with circuits, bodyweight exercises and running. Builds total-body fitness in a motivating team atmosphere.",
     "Outdoor groepstraining met circuits, lichaamseigen oefeningen en hardlopen. Bouwt totale fitheid op in een motiverende teamsfeer."),
    ("bouldering",                "Bouldering",       "Boulderen",         None,                    C.outdoor_adventure, "landscape",      [2,3,4,5,4,5,4,5,4,1,1,2,4,2],
     "indoor", "solo",
     "Low-height climbing without ropes on indoor walls. Problem-solve routes that test grip strength, balance and technique.",
     "Klimmen op lage hoogte zonder touwen op indoorwanden. Los routes op die grijpkracht, balans en techniek testen."),
    ("climbing",                  "Climbing",         "Klimmen",           None,                    C.outdoor_adventure, "landscape",      [2,3,4,4,4,5,4,5,4,1,1,2,3,2],
     "indoor", "partner",
     "Rope climbing on tall indoor walls with a belaying partner. Covers lead climbing, top-rope and technique development.",
     "Touwklimmen op hoge indoorwanden met een zekerpartner. Omvat voorklimmen, topklimmen en technieksessies."),
    # ("climbing_bouldering_sport", "Climbing",         "Klimmen",           "Bouldering/Sport Climbing",C.outdoor_adventure,"landscape",    [2,3,4,5,4,5,4,5,4,1,1,2,3,2]),
    ("fitness_outdoor",           "Outdoor Fitness",  "Fitness outdoor",   None,                    C.outdoor_adventure, "landscape",      [3,2,3,4,4,4,4,3,2,1,1,3,2,2],
     "outdoor", "group",
     "Outdoor fitness session combining bodyweight exercises, short runs and functional movements in the open air.",
     "Buitenfitnesssessie die lichaamseigen oefeningen, korte hardloopjes en functionele bewegingen in de buitenlucht combineert."),
    ("next_level_outdoor",        "Next Level Outdoor","Next level outdoor",None,                   C.outdoor_adventure, "landscape",      [3,3,4,4,5,4,5,4,3,1,1,3,2,2],
     "outdoor", "group",
     "Advanced outdoor training with challenging circuits, obstacle elements and endurance drills. For those seeking a tough workout.",
     "Gevorderde buitentraining met uitdagende circuits, obstakelelementen en duurdrills. Voor wie een zware workout zoekt."),
    ("sailing",                   "Sailing",          "Zeilen",            None,                    C.outdoor_adventure, "sailing",        [3,3,3,5,3,3,3,4,2,1,1,3,5,3],
     "outdoor", "group",
     "Learn to sail on inland waters. Covers boat handling, wind reading and basic manoeuvres in small keelboats or dinghies.",
     "Leer zeilen op binnenwateren. Behandelt bootbehandeling, windlezen en basismanoeuvres in kleine kielbootjes of jollen."),
    ("surfing",                   "Surfing",          "Surfen",            "Introduction",          C.outdoor_adventure, None,             [2,2,4,5,4,4,4,5,3,1,1,2,3,2],
     "outdoor", "group",
     "Introduction to surfing covering paddling, pop-up technique and wave reading. Sessions held at outdoor surf locations.",
     "Introductie tot surfen met peddelen, pop-uptechniek en golflezen. Sessies op buitensurflocaties."),
    ("survival_run",              "Obstacle Run",     "Survivalrun",       None,                    C.outdoor_adventure, "directions_run", [2,4,4,5,5,5,5,5,4,2,1,2,4,1],
     "outdoor", "solo",
     "Obstacle course training combining trail running with climbing, crawling and carrying challenges. Builds total-body resilience.",
     "Obstacleruntraining die trailrunning combineert met klim-, kruip- en draaguitdagingen. Bouwt totale lichamelijke weerbaarheid op."),

    # -------------------------------------------------------------------------
    # Creative & cultural
    # -------------------------------------------------------------------------
    # ("drawing_painting",         "Drawing & Painting",  "Tekenen - schilderen",  None,              C.creative_cultural, "palette",        [1,1,1,4,1,1,1,3,2,1,1,1,1,4]),
    # ("drawing_painting_life",    "Drawing & Painting",  "Tekenen - schilderen",  "Life Drawing",    C.creative_cultural, "palette",        [2,1,1,5,1,1,1,3,2,1,1,2,2,4]),
    # ("guitar",                   "Guitar",              "Gitaar",                None,              C.creative_cultural, "music_note",     [2,1,1,3,1,1,1,3,3,1,1,2,2,4]),
    # ("literature",               "Literature",          "Literatuur",            None,              C.creative_cultural, "menu_book",      [2,1,1,4,1,1,1,2,1,1,1,2,2,4]),
    # ("literature_genre_fiction", "Literature",          "Literatuur",            "Genre Fiction",   C.creative_cultural, "menu_book",      [2,1,1,3,1,1,1,1,1,1,1,2,1,4]),
    # ("literature_gore_poetry",   "Literature",          "Literatuur",            "Gore Poetry",     C.creative_cultural, "menu_book",      [2,1,1,4,1,1,1,2,1,1,1,2,2,3]),
    # ("literature_poetry",        "Literature",          "Literatuur",            "Poetry",          C.creative_cultural, "menu_book",      [2,1,1,4,1,1,1,2,1,1,1,2,2,5]),
    # ("literature_poetry_visual", "Literature",          "Literatuur",            "Poetry & Visual Art",C.creative_cultural,"menu_book",    [2,1,1,5,1,1,1,3,2,1,1,2,3,5]),
    # ("literature_short_story",   "Literature",          "Literatuur",            "Short Story",     C.creative_cultural, "menu_book",      [2,1,1,4,1,1,1,2,1,1,1,2,2,4]),
    # ("photography",              "Photography",         "Fotografie",            None,              C.creative_cultural, "photo_camera",   [2,1,1,4,1,1,1,3,2,1,1,2,2,4]),
    # ("singer_songwriter",        "Singer-Songwriter",   "Singer-songwriter",     None,              C.creative_cultural, "music_note",     [1,1,1,4,1,1,1,3,1,1,1,1,1,4]),
    # ("theatre",                  "Theatre",             "Theater",               None,              C.creative_cultural, "theater_comedy", [4,1,2,5,2,1,2,5,3,1,1,5,2,3]),
    # ("theatre_improv",           "Theatre Improvisation","Theater Improvisatie",  "Improv Theatre",  C.creative_cultural, "theater_comedy", [5,1,2,5,2,1,2,5,3,1,1,5,3,2]),
    # ("vocals",                   "Vocals",              "Zang",                  None,              C.creative_cultural, "music_note",     [2,1,1,4,1,1,1,3,1,1,1,2,1,4]),

    # -------------------------------------------------------------------------
    # Excluded from NN index — seeded for metadata completeness only.
    # These doc IDs are listed in EXCLUDED_ACTIVITY_IDS in main.py and are
    # filtered out at startup before the index is built.
    # -------------------------------------------------------------------------

    # Meet & Play event formats
    # ("beach_volleyball_meetplay",      "Beach Volleyball",  "Beachvolleybal",   "Meet & Play",           C.team_sports,   "sports_volleyball",  [5,2,4,4,4,4,5,5,3,1,4,5,3,1]),
    # ("volleyball_meetplay",            "Volleyball",        "Volleybal",        "Meet & Play",           C.team_sports,   "sports_volleyball",  [5,2,4,4,4,3,5,4,3,1,5,5,3,1]),
    # ("tennis_meetplay",                "Tennis",            "Tennis",           "Meet & Play",           C.racket_sports, "sports_tennis",      [4,2,4,4,4,3,4,4,3,1,5,4,3,1]),
    # ("meet_and_play_beach_volleyball", "Meet & Play",       "Meet & Play",      "Beach Volleyball",      C.team_sports,   "sports_volleyball",  [5,2,4,4,4,3,5,4,3,1,5,5,3,1]),
    # ("meet_and_play_basketball",       "Meet & Play",       "Meet & Play",      "Basketball",            C.team_sports,   "sports_basketball",  [5,2,4,4,4,3,5,4,3,3,5,5,3,1]),
    # ("meet_and_play_volleyball",       "Meet & Play",       "Meet & Play",      "Volleyball",            C.team_sports,   "sports_volleyball",  [5,2,4,4,4,3,5,4,3,1,5,5,3,1]),
    # ("meet_and_play_tennis",           "Meet & Play",       "Meet & Play",      "Tennis",                C.racket_sports, "sports_tennis",      [4,2,4,4,4,3,4,4,3,1,5,4,3,1]),

    # Internal competition
    # ("internal_comp",    "Internal Competition", "Interne Competitie",    "Customer Participation", C.team_sports,        None,             [4,5,3,4,4,3,4,3,2,1,4,4,4,1]),

    # Assessment & advisory services
    # ("fms_test",                 "FMS Test",        "FMS-test",          None,                    C.fitness_strength,  None,             [1,1,1,2,1,1,1,3,2,1,1,1,1,2]),
    # ("run_analysis",             "Running Analysis", "Hardloopanalyse",  None,                    C.individual_sports, None,             [1,1,1,2,1,1,2,2,1,1,1,1,2,2]),
    # ("nutrition_advice",         "Nutrition Advice", "Voedingsadvies",   "General",               C.creative_cultural, None,             [1,1,1,2,1,1,1,1,1,1,1,1,1,3]),
    # ("nutrition_advice_medical", "Nutrition Advice", "Voedingsadvies",   "Medical/Sport-focused", C.creative_cultural, None,             [1,2,1,2,1,1,1,1,1,1,1,1,2,3]),

    # Generic umbrella entries (not specific activities)
    # ("culture",      "Culture",     "Cultuur",   None, C.creative_cultural, None,             [3,1,1,3,1,1,1,2,2,1,1,3,2,4]),
    # ("mental_sport", "Mental Sports Coaching", "Mentale sportbegeleiding", None, C.mind_body, "self_improvement", [2,1,1,3,1,1,1,1,1,1,1,2,2,5]),

    # One-off events
    # ("lecture",        "Lecture",             "Lezing",           None,         C.creative_cultural, "menu_book",      [2,1,1,2,1,1,1,1,1,1,1,2,2,4]),
    # ("performance",    "Performance / Show",  "Voorstelling",     None,         C.creative_cultural, "theater_comedy", [3,1,1,3,1,1,1,2,2,1,1,3,2,4]),
    # ("workshop",       "Workshop",            "Workshop",         None,         C.creative_cultural, None,             [3,1,1,3,1,1,1,2,2,1,1,3,2,3]),
    # ("spinning_movie", "Spinning Movie Night","Spinning Movie night", "Movie Night", C.group_cardio, "directions_bike",[3,1,2,2,4,2,5,2,1,1,1,3,1,2]),
    # ("spinning_ftp",   "Spinning FTP Test",   "Spinning FTP-test", None,        C.group_cardio,     "directions_bike",[1,4,2,2,5,2,5,2,1,1,1,1,2,1]),
]


# ---------------------------------------------------------------------------
# Seed
# ---------------------------------------------------------------------------

def seed() -> None:
    print("Initialising Firebase…")
    get_app()
    db = get_db()

    collection = db.collection("activities")
    batch = db.batch()
    batch_count = 0
    total = 0

    for doc_id, name_en, name_nl, extra, category, icon, scores, environment, group_type, description, description_nl in ACTIVITIES:
        weights = w(scores)
        data: dict = {
            "name": name_en,
            "nameNl": name_nl,
            "extra": extra,
            "category": category.value,  # store the slug string
            "icon": icon,
            "imageUrl": None,
            "weights": weights,
            "environment": environment,
            "groupType": group_type,
            "description": description,
            "descriptionNl": description_nl,
        }

        ref = collection.document(doc_id)
        batch.set(ref, data)
        batch_count += 1
        total += 1

        # Firestore batches are limited to 500 operations
        if batch_count == 499:
            batch.commit()
            print(f"  Committed batch of {batch_count} documents…")
            batch = db.batch()
            batch_count = 0

    if batch_count > 0:
        batch.commit()

    print(f"Done — seeded {total} activities into `activities` collection.")


if __name__ == "__main__":
    seed()
