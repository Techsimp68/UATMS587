"""Public project catalog. Statuses must reflect actual project stages."""

PROJECTS = (
    {"slug": "vantacore-website", "title": "VantaCore Website", "category": "Web engineering",
     "status": "Completed", "audiences": ("business",),
     "business_summary": "A Flask-powered website with responsive layouts, shared templates and Azure deployment.",
     "nerd_summary": "", "technologies": ("Python", "Flask", "Azure")},
    {"slug": "solostack", "title": "SoloStack", "category": "SaaS development",
     "status": "In progress", "audiences": ("business",),
     "business_summary": "A SaaS project to help solo developers organize income, taxes and salary planning.",
     "nerd_summary": "", "technologies": ("SaaS", "Product design")},
    {"slug": "forgewell", "title": "ForgeWell", "category": "Product concept",
     "status": "Planned", "audiences": ("business", "nerd"),
     "business_summary": "A planned fitness-tracking app exploring AI-assisted workouts and progress tracking.",
     "nerd_summary": "A fitness-app experiment: what if workout progress felt like leveling up?",
     "technologies": ("Fitness", "AI concepts", "Product design")},
    {"slug": "troubleshooting-assistant", "title": "Troubleshooting Assistant", "category": "Developer tools",
     "status": "Completed", "audiences": ("business",),
     "business_summary": "A C# project focused on diagnosing computer problems.",
     "nerd_summary": "", "technologies": ("C#", "Diagnostics")},
    {"slug": "the-lost-adventurer", "title": "The Lost Adventurer", "category": "RPG concept",
     "status": "Concept", "audiences": ("nerd",),
     "business_summary": "", "nerd_summary": "An RPG-style game idea: a world, its characters and possible mechanics.",
     "technologies": ("RPG", "Game design")},
    {"slug": "ai-assistant", "title": "AI Assistant", "category": "AI experiment",
     "status": "In progress", "audiences": ("nerd",),
     "business_summary": "", "nerd_summary": "An offline-first assistant exploring voice, personality and task support.",
     "technologies": ("AI", "Voice", "Experiments")},
    {"slug": "snake-rust", "title": "Snake (Rust)", "category": "Playable experiments",
     "status": "Completed", "audiences": ("nerd",),
     "business_summary": "", "nerd_summary": "A terminal Snake game built in Rust as a programming exercise.",
     "technologies": ("Rust", "Terminal", "Games")},
    {"slug": "react-workout-app", "title": "React Workout App", "category": "UI experiment",
     "status": "Prototype", "audiences": ("nerd",),
     "business_summary": "", "nerd_summary": "A React workout-app prototype from the original VantaCore project gallery.",
     "technologies": ("React", "UI")},
)

BUSINESS_SERVICES = (
    {"number": "01", "name": "Software & SaaS", "description": "Applications, dashboards and practical tools built around real problems."},
    {"number": "02", "name": "Automation & Integration", "description": "Reducing repetitive work and connecting systems into maintainable workflows."},
    {"number": "03", "name": "Technical Consulting", "description": "Architecture, project feasibility and technical planning for new ideas."},
)

NERD_INTERESTS = (
    {"name": "Game dev", "description": "Worlds, mechanics, prototypes and experiments."},
    {"name": "AI projects", "description": "Voice, characters, automation and unusual ideas."},
    {"name": "Build logs", "description": "What worked, what broke and what comes next."},
)


def projects_for(audience):
    """Apply an allowlisted audience filter, then select audience-specific copy."""
    if audience not in ("business", "nerd"):
        return []
    return [
        {**project, "summary": project[f"{audience}_summary"]}
        for project in PROJECTS
        if audience in project["audiences"]
    ]
