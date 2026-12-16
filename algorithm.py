def naive_search(text, pattern):
    """
    Mencari pattern di dalam text menggunakan Naive String Matching.
    Mengembalikan semua posisi awal kecocokan dan jumlah perbandingan karakter.
    """
    text = str(text).lower()
    pattern = str(pattern).lower()

    positions = []
    comparisons = 0
    n = len(text)
    m = len(pattern)

    if m == 0 or m > n:
        return positions, comparisons

    for i in range(n - m + 1):
        j = 0
        while j < m:
            comparisons += 1
            if text[i + j] != pattern[j]:
                break
            j += 1
        if j == m:
            positions.append(i)

    return positions, comparisons