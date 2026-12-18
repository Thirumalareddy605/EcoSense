def generate_rule_recommendations(result: dict) -> dict:
    category_totals = result["category_totals"]
    total = result["annual_kg"]
    ranked = sorted(category_totals.items(), key=lambda item: item[1], reverse=True)

    recommendations = []
    priority = "High"
    for category, emissions in ranked[:4]:
        if emissions <= 0:
            continue
        share = emissions / total * 100 if total else 0
        if category == "Transportation":
            title = "Reduce private-car travel"
            action = "Combine trips, use public transport, or replace short journeys with walking or cycling."
            long_action = "Consider a lower-emission vehicle or active-travel infrastructure when planning major travel."
        elif category == "Household Energy":
            title = "Reduce household energy demand"
            action = "Lower heating and electricity use, improve insulation, and switch off unused devices."
            long_action = "Evaluate a renewable electricity tariff or on-site renewable generation."
        elif category == "Food":
            title = "Shift toward lower-emission foods"
            action = "Replace a portion of beef or other high-emission foods with vegetables, pulses or alternatives."
            long_action = "Plan meals and consider lower-impact seasonal food purchasing."
        else:
            title = "Reduce waste and food waste"
            action = "Separate recycling and plan meals to reduce discarded food."
            long_action = "Choose reusable products and use available composting or anaerobic digestion services."
        recommendations.append({
            "title": title,
            "priority": priority,
            "explanation": f"This category contributes approximately {share:.1f}% of the estimated annual footprint.",
            "short_term": action,
            "long_term": long_action,
        })
        priority = "Medium" if priority == "High" else "Low"

    while len(recommendations) < 5:
        recommendations.append({
            "title": "Review your largest activity annually",
            "priority": "Low",
            "explanation": "A regular review helps identify recurring consumption patterns.",
            "short_term": "Record major household and travel activities for one week.",
            "long_term": "Recalculate your footprint after making durable lifestyle changes.",
        })

    return {
        "recommendations": recommendations[:5],
        "seven_day_plan": [
            "Day 1: Review the dashboard and identify the largest activity.",
            "Day 2: Replace one short car journey with walking or public transport.",
            "Day 3: Review food portions and plan meals for lower waste.",
            "Day 4: Turn off standby devices and reduce unnecessary heating or cooling.",
            "Day 5: Separate and clean recyclable waste.",
            "Day 6: Try one lower-emission meal.",
            "Day 7: Record this week's actions and revisit the what-if simulator.",
        ],
        "source": "rule-based",
    }
