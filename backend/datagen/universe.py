"""Builds the fictional universe deterministically (no randomness → reproducible ground truth).

Returns the :class:`Universe` plus a seed-employment map (person_id → firm_id) that the scenario uses
to author the initial WORKS_AT facts. Aliases are seeded on people/firms so the extraction pipeline's
entity-resolution has genuine variants to merge (e.g. "Rob Chen" vs "Robert Chen").
"""
from __future__ import annotations

from graph.ontology import Firm, FirmKind, Fund, Geography, NodeLabel, Person, Strategy

from datagen.models import Universe

# --------------------------------------------------------------------------- taxonomy

STRATEGIES = [
    Strategy(id="strat-asia-private-credit", name="Asia private credit",
             aliases=["Asian private credit", "APAC direct lending", "Asia credit"]),
    Strategy(id="strat-sea-growth-equity", name="SEA growth equity",
             aliases=["Southeast Asia growth", "SEA growth", "ASEAN growth equity"]),
    Strategy(id="strat-secondaries", name="Secondaries",
             aliases=["secondary funds", "LP-led secondaries", "GP-led secondaries"]),
    Strategy(id="strat-infra-debt", name="Infrastructure debt",
             aliases=["infra debt", "infrastructure credit"]),
    Strategy(id="strat-india-venture", name="India venture",
             aliases=["India VC", "Indian early-stage"]),
    Strategy(id="strat-china-buyout", name="China buyout",
             aliases=["Greater China buyout", "China control equity"]),
    Strategy(id="strat-realassets", name="Pan-Asia real assets",
             aliases=["Asia real assets", "real assets"]),
    Strategy(id="strat-climate-infra", name="Climate infrastructure",
             aliases=["climate infra", "energy transition infrastructure"]),
]

GEOGRAPHIES = [
    Geography(id="geo-apac", name="APAC", aliases=["Asia-Pacific", "Asia Pacific"]),
    Geography(id="geo-sea", name="Southeast Asia", aliases=["SEA", "ASEAN"]),
    Geography(id="geo-india", name="India", aliases=["Indian subcontinent"]),
    Geography(id="geo-china", name="China", aliases=["Greater China", "PRC"]),
    Geography(id="geo-japan-korea", name="Japan & Korea", aliases=["North Asia"]),
    Geography(id="geo-global", name="Global", aliases=["worldwide"]),
    Geography(id="geo-anz", name="Australia & NZ", aliases=["ANZ", "Australasia"]),
]

# --------------------------------------------------------------------------- firms

LP_FIRMS = [
    Firm(id="firm-meridian", name="Meridian Capital Partners", kind=FirmKind.LP,
         geography="geo-global", aliases=["Meridian", "Meridian Capital", "Meridian Partners"]),
    Firm(id="firm-tancred", name="Tancred Sovereign Wealth", kind=FirmKind.LP,
         geography="geo-apac", aliases=["Tancred", "Tancred SWF", "TSW"]),
    Firm(id="firm-harborline", name="Harborline Pension Trust", kind=FirmKind.LP,
         geography="geo-anz", aliases=["Harborline", "Harborline Pension"]),
    Firm(id="firm-cedargrove", name="Cedar Grove Endowment", kind=FirmKind.LP,
         geography="geo-global", aliases=["Cedar Grove", "Cedargrove"]),
    Firm(id="firm-blackpine", name="Blackpine Family Office", kind=FirmKind.LP,
         geography="geo-china", aliases=["Blackpine", "Blackpine FO"]),
    Firm(id="firm-orient-mutual", name="Orient Mutual Assurance", kind=FirmKind.LP,
         geography="geo-japan-korea", aliases=["Orient Mutual", "Orient Assurance"]),
    Firm(id="firm-kestrel", name="Kestrel Fund-of-Funds", kind=FirmKind.LP,
         geography="geo-global", aliases=["Kestrel", "Kestrel FoF"]),
    Firm(id="firm-southbank", name="Southbank Superannuation", kind=FirmKind.LP,
         geography="geo-anz", aliases=["Southbank", "Southbank Super"]),
    Firm(id="firm-vantage-endow", name="Vantage University Endowment", kind=FirmKind.LP,
         geography="geo-global", aliases=["Vantage", "Vantage Endowment"]),
    Firm(id="firm-lumen", name="Lumen Insurance Group", kind=FirmKind.LP,
         geography="geo-sea", aliases=["Lumen", "Lumen Insurance"]),
    Firm(id="firm-goldreef", name="Gold Reef Investment Authority", kind=FirmKind.LP,
         geography="geo-sea", aliases=["Gold Reef", "Goldreef", "GRIA"]),
    Firm(id="firm-northwind", name="Northwind Capital Advisors", kind=FirmKind.LP,
         geography="geo-india", aliases=["Northwind", "Northwind Advisors"]),
]

GP_FIRMS = [
    Firm(id="firm-arclight", name="Arclight Asia", kind=FirmKind.GP,
         geography="geo-apac", aliases=["Arclight", "Arclight Asia Partners"]),
    Firm(id="firm-summit-peak", name="Summit Peak Capital", kind=FirmKind.GP,
         geography="geo-sea", aliases=["Summit Peak", "SPC"]),
    Firm(id="firm-jadewater", name="Jadewater Partners", kind=FirmKind.GP,
         geography="geo-china", aliases=["Jadewater", "Jade Water"]),
    Firm(id="firm-banyan", name="Banyan Growth Capital", kind=FirmKind.GP,
         geography="geo-sea", aliases=["Banyan", "Banyan Growth"]),
    Firm(id="firm-indus-vale", name="Indus Vale Ventures", kind=FirmKind.GP,
         geography="geo-india", aliases=["Indus Vale", "IVV"]),
    Firm(id="firm-stormpetrel", name="Storm Petrel Secondaries", kind=FirmKind.GP,
         geography="geo-global", aliases=["Storm Petrel", "Stormpetrel"]),
    Firm(id="firm-terrafirma", name="Terra Firma Infrastructure", kind=FirmKind.GP,
         geography="geo-apac", aliases=["Terra Firma", "Terrafirma Infra"]),
    Firm(id="firm-brightstraits", name="Bright Straits Capital", kind=FirmKind.GP,
         geography="geo-sea", aliases=["Bright Straits", "Brightstraits"]),
]

# --------------------------------------------------------------------------- funds

FUNDS = [
    Fund(id="fund-arclight-credit-iii", name="Arclight Asia Credit Fund III",
         gp_firm_id="firm-arclight", strategy_id="strat-asia-private-credit",
         geography_id="geo-apac", vintage=2024, target_size_musd=1200,
         aliases=["Arclight Credit III", "AACF III"]),
    Fund(id="fund-summit-growth-ii", name="Summit Peak SEA Growth II",
         gp_firm_id="firm-summit-peak", strategy_id="strat-sea-growth-equity",
         geography_id="geo-sea", vintage=2024, target_size_musd=800,
         aliases=["Summit Peak Growth II", "SPSG II"]),
    Fund(id="fund-jadewater-buyout-v", name="Jadewater China Buyout V",
         gp_firm_id="firm-jadewater", strategy_id="strat-china-buyout",
         geography_id="geo-china", vintage=2023, target_size_musd=1500,
         aliases=["Jadewater Buyout V", "JCB V"]),
    Fund(id="fund-banyan-growth-iii", name="Banyan SEA Growth Fund III",
         gp_firm_id="firm-banyan", strategy_id="strat-sea-growth-equity",
         geography_id="geo-sea", vintage=2024, target_size_musd=650,
         aliases=["Banyan Growth III", "BSGF III"]),
    Fund(id="fund-indus-venture-ii", name="Indus Vale India Venture II",
         gp_firm_id="firm-indus-vale", strategy_id="strat-india-venture",
         geography_id="geo-india", vintage=2024, target_size_musd=400,
         aliases=["Indus Vale Venture II", "IVV II"]),
    Fund(id="fund-stormpetrel-sec-iv", name="Storm Petrel Secondaries IV",
         gp_firm_id="firm-stormpetrel", strategy_id="strat-secondaries",
         geography_id="geo-global", vintage=2024, target_size_musd=2000,
         aliases=["Storm Petrel Sec IV", "SPS IV"]),
    Fund(id="fund-terrafirma-infra-ii", name="Terra Firma Asia Infra Debt II",
         gp_firm_id="firm-terrafirma", strategy_id="strat-infra-debt",
         geography_id="geo-apac", vintage=2023, target_size_musd=1100,
         aliases=["Terra Firma Infra Debt II", "TFID II"]),
    Fund(id="fund-brightstraits-credit-i", name="Bright Straits Asia Credit I",
         gp_firm_id="firm-brightstraits", strategy_id="strat-asia-private-credit",
         geography_id="geo-sea", vintage=2024, target_size_musd=500,
         aliases=["Bright Straits Credit I", "BSAC I"]),
    Fund(id="fund-arclight-climate-i", name="Arclight Climate Infrastructure I",
         gp_firm_id="firm-arclight", strategy_id="strat-climate-infra",
         geography_id="geo-apac", vintage=2024, target_size_musd=900,
         aliases=["Arclight Climate I", "ACI I"]),
    Fund(id="fund-jadewater-realassets-ii", name="Jadewater Pan-Asia Real Assets II",
         gp_firm_id="firm-jadewater", strategy_id="strat-realassets",
         geography_id="geo-apac", vintage=2023, target_size_musd=1300,
         aliases=["Jadewater Real Assets II", "JRA II"]),
]

# --------------------------------------------------------------------------- people
# (person_id, full_name, role, seed_firm_id, aliases)

_PEOPLE_SEED: list[tuple[str, str, str, str, list[str]]] = [
    # Meridian (LP)
    ("p-rob-chen", "Robert Chen", "Head of Private Markets", "firm-meridian",
     ["Rob Chen", "Rob Chen, Meridian", "Robert Chen at Meridian Capital"]),
    ("p-anita-rao", "Anita Rao", "Senior Investment Director", "firm-meridian",
     ["Anita Rao", "A. Rao"]),
    # Tancred (LP)
    ("p-yusuf-idris", "Yusuf Idris", "Deputy CIO", "firm-tancred",
     ["Yusuf Idris", "Y. Idris"]),
    ("p-mei-lin", "Mei Lin Tan", "Portfolio Manager, Private Credit", "firm-tancred",
     ["Mei Lin", "Mei Lin Tan", "Ms Tan"]),
    # Harborline (LP)
    ("p-david-okafor", "David Okafor", "Head of Alternatives", "firm-harborline",
     ["Dave Okafor", "David Okafor"]),
    # Cedar Grove (LP)
    ("p-priya-nair", "Priya Nair", "Investment Officer", "firm-cedargrove",
     ["Priya Nair", "P. Nair"]),
    ("p-tomás-vidal", "Tomas Vidal", "Managing Director", "firm-cedargrove",
     ["Tomas Vidal", "Tomás Vidal", "Tom Vidal"]),
    # Blackpine (LP)
    ("p-grace-wong", "Grace Wong", "Principal", "firm-blackpine",
     ["Grace Wong", "G. Wong"]),
    # Orient Mutual (LP)
    ("p-kenji-sato", "Kenji Sato", "Head of Overseas Investments", "firm-orient-mutual",
     ["Kenji Sato", "K. Sato"]),
    # Kestrel (LP)
    ("p-laura-mensah", "Laura Mensah", "Partner", "firm-kestrel",
     ["Laura Mensah", "L. Mensah"]),
    ("p-sanjay-gupta", "Sanjay Gupta", "Senior Associate", "firm-kestrel",
     ["Sanjay Gupta", "S. Gupta"]),
    # Southbank (LP)
    ("p-emma-clarke", "Emma Clarke", "Portfolio Manager", "firm-southbank",
     ["Emma Clarke", "E. Clarke"]),
    # Vantage (LP)
    ("p-michael-brandt", "Michael Brandt", "Chief Investment Officer", "firm-vantage-endow",
     ["Mike Brandt", "Michael Brandt", "M. Brandt"]),
    # Lumen (LP)
    ("p-siti-rahman", "Siti Rahman", "Head of Alternatives", "firm-lumen",
     ["Siti Rahman", "S. Rahman"]),
    # Gold Reef (LP)
    ("p-farah-aziz", "Farah Aziz", "Investment Director", "firm-goldreef",
     ["Farah Aziz", "F. Aziz"]),
    # Northwind (LP)
    ("p-arjun-mehta", "Arjun Mehta", "Managing Partner", "firm-northwind",
     ["Arjun Mehta", "A. Mehta"]),
    # Arclight (GP)
    ("p-helen-zhou", "Helen Zhou", "Managing Partner", "firm-arclight",
     ["Helen Zhou", "H. Zhou"]),
    ("p-marcus-tan", "Marcus Tan", "Partner, IR", "firm-arclight",
     ["Marcus Tan", "M. Tan"]),
    # Summit Peak (GP)
    ("p-olivia-ng", "Olivia Ng", "Founding Partner", "firm-summit-peak",
     ["Olivia Ng", "O. Ng"]),
    ("p-ben-carter", "Ben Carter", "Head of Investor Relations", "firm-summit-peak",
     ["Ben Carter", "Benjamin Carter"]),
    # Jadewater (GP)
    ("p-lily-huang", "Lily Huang", "Partner", "firm-jadewater",
     ["Lily Huang", "L. Huang"]),
    # Banyan (GP)
    ("p-raj-patel", "Raj Patel", "Managing Director", "firm-banyan",
     ["Raj Patel", "R. Patel"]),
    ("p-nadia-hassan", "Nadia Hassan", "IR Partner", "firm-banyan",
     ["Nadia Hassan", "N. Hassan"]),
    # Indus Vale (GP)
    ("p-vikram-shah", "Vikram Shah", "General Partner", "firm-indus-vale",
     ["Vikram Shah", "V. Shah"]),
    # Storm Petrel (GP)
    ("p-claire-dubois", "Claire Dubois", "Partner, Secondaries", "firm-stormpetrel",
     ["Claire Dubois", "C. Dubois"]),
    ("p-henry-adler", "Henry Adler", "Managing Partner", "firm-stormpetrel",
     ["Henry Adler", "H. Adler"]),
    # Terra Firma (GP)
    ("p-sophia-reyes", "Sophia Reyes", "Head of Fundraising", "firm-terrafirma",
     ["Sophia Reyes", "S. Reyes"]),
    # Bright Straits (GP)
    ("p-daniel-lim", "Daniel Lim", "Founding Partner", "firm-brightstraits",
     ["Daniel Lim", "Dan Lim"]),
    # Independent placement agent (starts unaffiliated-ish, used in job switches)
    ("p-isabelle-moreau", "Isabelle Moreau", "Placement Agent", "firm-kestrel",
     ["Isabelle Moreau", "Isabelle Moreau, Kestrel"]),
    ("p-george-frost", "George Frost", "Senior Advisor", "firm-vantage-endow",
     ["George Frost", "G. Frost"]),
]


def build_universe() -> tuple[Universe, dict[str, str]]:
    """Return the deterministic universe and the seed-employment map (person_id → firm_id)."""
    people: list[Person] = []
    seed_employment: dict[str, str] = {}
    for pid, name, role, firm_id, aliases in _PEOPLE_SEED:
        people.append(Person(id=pid, name=name, role=role, aliases=aliases))
        seed_employment[pid] = firm_id

    universe = Universe(
        strategies=STRATEGIES,
        geographies=GEOGRAPHIES,
        firms=LP_FIRMS + GP_FIRMS,
        funds=FUNDS,
        people=people,
    )
    return universe, seed_employment


def lp_firm_ids() -> list[str]:
    return [f.id for f in LP_FIRMS]


def gp_firm_ids() -> list[str]:
    return [f.id for f in GP_FIRMS]
