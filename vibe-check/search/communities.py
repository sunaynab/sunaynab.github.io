"""Stack Exchange communities that stand in for the quiz topics in the prototype."""

COMMUNITIES = {
    "diy": ["diy", "woodworking"],
    "food": ["cooking", "coffee"],
    "tech": ["raspberrypi"],
    "science": ["astronomy"],
    "gaming": ["boardgames"],
    "pets": ["pets"],
    "money": ["money"],
    "travel": ["travel", "outdoors"],
    "fitness": ["fitness"],
    "books": ["literature", "scifi"],
}
SITES = [site for sites in COMMUNITIES.values() for site in sites]
TOPIC = {site: topic for topic, sites in COMMUNITIES.items() for site in sites}
