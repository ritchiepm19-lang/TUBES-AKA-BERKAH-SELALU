import time


def naive_string_match(text: str, pattern: str) -> tuple[list[int], int]:
    """
    Mencari semua indeks awal kemunculan `pattern` di dalam `text`
    menggunakan algoritma Naive String Matching.

    Mengembalikan:
    - matches: daftar indeks awal kecocokan
    - comparisons: total perbandingan karakter yang dilakukan
    """
    n = len(text)
    m = len(pattern)
    matches = []
    comparisons = 0

    if m == 0 or n < m:
        return matches, comparisons

    # Geser pattern dari indeks 0 sampai n - m
    for i in range(n - m + 1):
        j = 0
        # Cocokkan karakter satu per satu
        while j < m:
            comparisons += 1
            if text[i + j] != pattern[j]:
                break
            j += 1

        # Jika seluruh karakter pattern cocok
        if j == m:
            matches.append(i)

    return matches, comparisons


def detect_sentiment_keywords(reviews: list[str], sentiment_words: dict[str, str]) -> dict:
    """
    Mendeteksi kemunculan kata sentimen pada kumpulan teks ulasan.
    `sentiment_words` berisi mapping {kata_kunci: label_sentimen}.
    """
    start_time = time.perf_counter()

    total_comparisons = 0
    results = []

    for idx, review in enumerate(reviews):
        # Normalisasi huruf kecil agar pencarian tidak case-sensitive
        clean_text = review.lower()
        found_in_review = []

        for word, sentiment in sentiment_words.items():
            clean_word = word.lower()
            positions, comps = naive_string_match(clean_text, clean_word)
            total_comparisons += comps

            if positions:
                found_in_review.append({
                    "keyword": word,
                    "sentiment": sentiment,
                    "count": len(positions),
                    "positions": positions,
                })

        results.append({
            "review_index": idx,
            "matches": found_in_review,
        })

    elapsed_time = time.perf_counter() - start_time

    return {
        "results": results,
        "total_comparisons": total_comparisons,
        "elapsed_seconds": elapsed_time,
    }


if __name__ == "__main__":
    # Contoh sampel ulasan produk (bisa diganti dengan data dari CSV Amazon Dataset)
    sample_reviews = [
        "Great quality product, very sturdy and works well!",
        "Terrible packaging, the item arrived broken and disappointed me.",
        "Awesome value for the price, though shipping was a bit slow.",
        "Not great at all, cheap material and fake brand claim.",
    ]

    sentiment_dictionary = {
        "great": "positif",
        "awesome": "positif",
        "sturdy": "positif",
        "broken": "negatif",
        "disappointed": "negatif",
        "fake": "negatif",
    }

    summary = detect_sentiment_keywords(sample_reviews, sentiment_dictionary)

    for item in summary["results"]:
        print(f"Ulasan #{item['review_index']}:")
        if not item["matches"]:
            print("  - Tidak ada kata sentimen terdeteksi.")
        else:
            for m in item["matches"]:
                print(
                    f"  - Kata '{m['keyword']}' ({m['sentiment']}): "
                    f"muncul {m['count']}x di indeks {m['positions']}"
                )

    print("\n--- Ringkasan Performa ---")
    print(f"Total perbandingan karakter : {summary['total_comparisons']}")
    print(f"Waktu eksekusi              : {summary['elapsed_seconds']:.6f} detik")