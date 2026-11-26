"""Generate data/sample_reviews.csv: 150 synthetic reviews across 3 locations (seeded, no real data)."""
import csv, random
random.seed(7)
LOC = ["Jaipur - MI Road", "Jaipur - Vaishali", "Delhi - Saket"]
POS = {
 "staff": ["The staff were friendly and attentive.", "Our waiter was polite and helpful.", "Lovely team, very welcoming."],
 "quality": ["The food was delicious and fresh.", "The coffee was excellent.", "Tasty dishes, loved the pasta."],
 "price": ["Prices are very reasonable.", "Great value for the money.", "Quite affordable."],
 "cleanliness": ["The place was spotless.", "Very clean and hygienic.", "Tables were tidy."],
 "wait_time": ["Service was quick.", "No waiting, we were seated promptly.", "Food arrived fast."],
 "service": ["Customer support resolved my issue quickly.", "Excellent service overall.", "Helpdesk was responsive."],
}
NEG = {
 "staff": ["The staff were rude.", "The manager was dismissive and arrogant.", "Our waiter was careless."],
 "quality": ["The food was cold and bland.", "The coffee tasted burnt.", "The burger was stale."],
 "price": ["It is overpriced.", "Way too expensive for what you get.", "The bill had hidden fees."],
 "cleanliness": ["The tables were dirty.", "The washroom was filthy.", "The place smelled bad."],
 "wait_time": ["We waited over an hour.", "Delivery was delayed.", "Very slow, we were ignored."],
 "service": ["Terrible service.", "Support never replied.", "The helpdesk was useless."],
}
CRISIS = [
 "I got food poisoning here and I am talking to a lawyer.", "Found a cockroach in my meal. Posting this on social media.",
 "A staff member was abusive and racist. This will go viral.", "My child had an allergic reaction, I will take legal action.",
 "Rats in the kitchen. Unsafe. I am calling the news channel.", "Got an expired item with mold on it. Reporting to the media.",
 "The food made me sick and I ended up in hospital.", "I will sue if nobody contacts me about this.",
]
rows = []
for i in range(150):
    r = random.random()
    if r < 0.06:
        text, rating = random.choice(CRISIS), 1
    else:
        mood = random.choice(["pos", "pos", "neg", "mix"])
        asps = random.sample(list(POS), random.choice([1, 2, 2, 3]))
        parts = []
        for a in asps:
            use_pos = mood == "pos" or (mood == "mix" and random.random() < 0.5)
            parts.append(random.choice((POS if use_pos else NEG)[a]))
        text = " ".join(parts)
        npos = sum(p in sum(POS.values(), []) for p in parts)
        rating = max(1, min(5, round(1 + 4 * npos / len(parts) + random.choice([-0.4, 0, 0.4]))))
    rows.append([f"R{i+1:03d}", random.choice(LOC), rating, text])
with open("data/sample_reviews.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["id", "location", "rating", "text"]); w.writerows(rows)
print(len(rows))
