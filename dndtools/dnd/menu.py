# -*- coding: utf-8 -*-


class MenuItem:
    def __init__(self):
        pass

    RULEBOOKS = "rulebooks"

    class Rulebooks:
        def __init__(self):
            pass

        RULEBOOKS = "rulebooks"
        EDITIONS = "editions"
        CORE_3_5 = "core_3_5"
        SUPPLEMENTS_3_5 = "supplements_3_5"
        DRAGONLANCE_3_5 = "dragonlance_3_5"
        EBERRON_3_5 = "eberron_3_5"
        FORGOTTEN_REALMS_3_5 = "forgotten_realms_3_5"
        BOOKS_3_0 = "books_3_0"
        RULES = "rules"
        ALIGNMENT_DESCRIPTION = "alignment_description"

    HOW_TO_PLAY = "how_to_play"

    class HowToPlay:
        def __init__(self):
            pass

        RULES = "how_to_play_rules"
        CONDITIONS = "how_to_play_conditions"
        CLASSES = "how_to_play_classes"
        SKILLS = "how_to_play_skills"
        MAGIC = "how_to_play_magic"
        PSIONICS = "how_to_play_psionics"
        DEITIES = "how_to_play_deities"
        SPECIAL_ABILITIES = "special_abilities"
        EQUIPMENT = "how_to_play_equipment"
        BASIC = "how_to_play_basic"
        CARRYING = "how_to_play_carrying"
        COMBAT = "how_to_play_combat"
        SURROUNDINGS = "how_to_play_surroundings"
        TRAPS = "how_to_play_traps"
        TREASURE = "how_to_play_treasure"

    CHARACTER_OPTIONS = "character_options"

    class CharacterOptions:
        def __init__(self):
            pass

        CLASSES = "classes"
        FEATS = "feats"
        FEAT_CATEGORIES = "feat_categories"
        SKILLS = "skills"
        SKILL_TRICKS = "skill_tricks"
        TRAITS = "traits"
        FLAWS = "flaws"
        DEITIES = "deities"
        LANGUAGES = "languages"

    MAGIC = "magic"

    class Magic:
        def __init__(self):
            pass

        SPELLS = "spells"
        SCHOOLS = "schools"
        DESCRIPTORS = "descriptors"
        SHADOW_CASTING = "shadow_casting"
        INVOCATIONS = "invocations"
        PSIONICS = "psionics"
        AURAS = "auras"
        MANEUVERS = "maneuvers"
        DOMAINS = "domains"

    BESTIARY = "bestiary"

    class Bestiary:
        def __init__(self):
            pass

        RACES = "races"
        RACE_TYPES = "race_types"
        MONSTERS = "monsters"
        MONSTROUS_TYPES = "monstrous_types"
        MONSTROUS_TRAITS = "monstrous_traits"
        TEMPLATES = "templates"


    ITEMS = "items"

    class Items:
        def __init__(self):
            pass

        MAGICAL = "magical"
        MUNDANE_ALCHEMICAL = "mundane_alchemical"

    CONTACTS = "contacts"

    class Contacts:
        def __init__(self):
            pass

        NEWS = "news"
        CONTACT_US = "contact_us"
        STAFF = "staff"

    ANDROID = "android"

    class Android:
        def __init__(self):
            pass


def menu_item(menu_item_name):
    def menu_item_generator(old_function):
        def new_function(*args, **kwargs):
            if 'request' in kwargs:
                kwargs['request'].menu_item = menu_item_name
            else:
                args[0].menu_item = menu_item_name

            return old_function(*args, **kwargs)

        return new_function

    return menu_item_generator


def submenu_item(menu_item_name):
    def submenu_item_generator(old_function):
        def new_function(*args, **kwargs):
            if 'request' in kwargs:
                kwargs['request'].submenu_item = menu_item_name
            else:
                args[0].submenu_item = menu_item_name

            return old_function(*args, **kwargs)

        return new_function

    return submenu_item_generator