from algorithm import naive_search

def find_word_matches(text, words):
    found = []
    comparisons = 0
    for word in words:
        positions, count = naive_search(text, word)
        comparisons += count
        if positions:
            found.extend([word] * len(positions))
    return found, comparisons

def analyze_review(text, positive_words, negative_words):
    positive_matches, positive_comparisons = find_word_matches(text, positive_words)
    negative_matches, negative_comparisons = find_word_matches(text, negative_words)

    positive_count = len(positive_matches)
    negative_count = len(negative_matches)

    if positive_count > negative_count:
        sentiment = "positive"
    elif negative_count > positive_count:
        sentiment = "negative"
    else:
        sentiment = "neutral"

    return {
        "sentiment": sentiment,
        "positive_count": positive_count,
        "negative_count": negative_count,
        "positive_matches": positive_matches,
        "negative_matches": negative_matches,
        "comparisons": positive_comparisons + negative_comparisons
    }