let sentimentChart = null;
let sentimentTrendChart = null;
let hasAnalysis = false;

const $ = (id) => document.getElementById(id);
const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, ch => ({
  "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#039;"
}[ch]));

function showMessage(element, message, isError = false) {
  element.textContent = message;
  element.classList.toggle("error", isError);
}

$("csvFile").addEventListener("change", (event) => {
  $("fileName").textContent = event.target.files[0]?.name || "Pilih file CSV";
});

$("uploadBtn").addEventListener("click", async () => {
  const file = $("csvFile").files[0];
  if (!file) return showMessage($("uploadMessage"), "Pilih file CSV terlebih dahulu.", true);

  const formData = new FormData();
  formData.append("file", file);
  $("uploadBtn").disabled = true;
  $("uploadBtn").textContent = "Mengunggah...";

  try {
    const response = await fetch("/api/upload", { method: "POST", body: formData });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Upload gagal.");

    showMessage($("uploadMessage"), `Berhasil memuat ${data.total.toLocaleString("id-ID")} ulasan. Kolom teks: ${data.text_column}.`);
    $("datasetCount").textContent = `${data.total.toLocaleString("id-ID")} data`;
    $("dataLimit").value = data.total;
    renderPreview(data.preview);
  } catch (error) {
    showMessage($("uploadMessage"), error.message, true);
  } finally {
    $("uploadBtn").disabled = false;
    $("uploadBtn").textContent = "Upload Dataset";
  }
});

function renderPreview(items) {
  $("previewBody").innerHTML = items.map(item => `
    <tr><td>${escapeHtml(item.review_id)}</td><td>${escapeHtml(item.title || "-")}</td>
    <td class="review-text">${escapeHtml(item.text)}</td><td>${escapeHtml(item.rating || "-")}</td></tr>
  `).join("") || '<tr><td colspan="4" class="empty-cell">Tidak ada data.</td></tr>';
}

function wordsFrom(id) {
  return $(id).value.split(",").map(word => word.trim()).filter(Boolean);
}

$("analyzeBtn").addEventListener("click", async () => {
  const limit = Number($("dataLimit").value);
  if (!Number.isInteger(limit) || limit < 1) {
    return showMessage($("analysisMessage"), "Jumlah ulasan harus berupa bilangan bulat positif.", true);
  }

  $("analyzeBtn").disabled = true;
  $("analyzeBtn").textContent = "Memproses...";
  showMessage($("analysisMessage"), "Algoritma sedang memproses dataset...");

  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({
        positive_words: wordsFrom("positiveWords"),
        negative_words: wordsFrom("negativeWords"),
        limit
      })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Analisis gagal.");

    const displayedResults = data.results.filter(item =>
      item.positive_matches.length > 0 || item.negative_matches.length > 0
    );
    updateDashboard(data.summary);
    renderResults(displayedResults);
    updateTrendChart(displayedResults);
    hasAnalysis = true;
    $("chartEmpty").style.display = "none";
    $("trendChartEmpty").style.display = displayedResults.length ? "none" : "grid";
    showMessage($("analysisMessage"), "Analisis berhasil diselesaikan.");
  } catch (error) {
    showMessage($("analysisMessage"), error.message, true);
  } finally {
    $("analyzeBtn").disabled = false;
    $("analyzeBtn").textContent = "▶ Jalankan Analisis";
  }
});

function updateDashboard(summary) {
  $("totalStat").textContent = summary.total.toLocaleString("id-ID");
  $("positiveStat").textContent = summary.positive.toLocaleString("id-ID");
  $("negativeStat").textContent = summary.negative.toLocaleString("id-ID");
  $("neutralStat").textContent = summary.neutral.toLocaleString("id-ID");
  $("positivePercent").textContent = `${summary.positive_percent}% dari ulasan`;
  $("negativePercent").textContent = `${summary.negative_percent}% dari ulasan`;
  $("neutralPercent").textContent = `${summary.neutral_percent}% dari ulasan`;
  $("timeStat").textContent = `${summary.execution_ms} ms`;
  $("comparisonStat").textContent = summary.comparisons.toLocaleString("id-ID");
  $("matchStat").textContent = summary.matches.toLocaleString("id-ID");

  if (sentimentChart) sentimentChart.destroy();
  sentimentChart = new Chart($("sentimentChart"), {
    type: "doughnut",
    data: {
      labels: ["Positif", "Negatif", "Netral"],
      datasets: [{
        data: [summary.positive, summary.negative, summary.neutral],
        backgroundColor: ["#39d6a0", "#ff7185", "#8293ad"],
        borderColor: "#111b2e",
        borderWidth: 5,
        hoverOffset: 7
      }]
    },
    options: {
      maintainAspectRatio: false,
      cutout: "68%",
      plugins: {
        legend: {position: "bottom", labels: {color: "#b7c6dc", padding: 20, usePointStyle: true}},
        tooltip: {enabled: true}
      }
    }
  });
}

function updateTrendChart(items) {
  if (!items.length) {
    if (sentimentTrendChart) sentimentTrendChart.destroy();
    sentimentTrendChart = null;
    return;
  }

  let positive = 0;
  let negative = 0;
  const labels = [];
  const positiveData = [];
  const negativeData = [];

  items.forEach((item, index) => {
    positive += item.positive_matches.length;
    negative += item.negative_matches.length;
    labels.push(index + 1);
    positiveData.push(positive);
    negativeData.push(negative);
  });

  if (sentimentTrendChart) sentimentTrendChart.destroy();
  sentimentTrendChart = new Chart($("sentimentTrendChart"), {
    type: "line",
    data: {
      labels,
      datasets: [
        {
          label: "Positif",
          data: positiveData,
          borderColor: "#39d6a0",
          backgroundColor: "rgba(57, 214, 160, 0.12)",
          borderWidth: 2,
          fill: true,
          tension: 0.35,
          pointRadius: 2
        },
        {
          label: "Negatif",
          data: negativeData,
          borderColor: "#ff7185",
          backgroundColor: "rgba(255, 113, 133, 0.10)",
          borderWidth: 2,
          fill: true,
          tension: 0.35,
          pointRadius: 2
        }
      ]
    },
    options: {
      maintainAspectRatio: false,
      plugins: {
        legend: {position: "bottom", labels: {color: "#b7c6dc", padding: 20, usePointStyle: true}},
        tooltip: {enabled: true}
      }
    }
  });
}

function renderResults(items) {
  $("resultBody").innerHTML = items.map(item => {
    const cls = `sentiment-${item.sentiment}`;
    const label = item.sentiment === "positive" ? "Positif" : item.sentiment === "negative" ? "Negatif" : "Netral";
    return `<tr>
      <td class="review-text">${highlightMatches(item.text, item.positive_matches, item.negative_matches)}</td>
      <td>${escapeHtml(item.positive_matches.join(", ") || "-")}</td>
      <td>${escapeHtml(item.negative_matches.join(", ") || "-")}</td>
      <td><span class="sentiment-badge ${cls}">${label}</span></td>
    </tr>`;
  }).join("") || '<tr><td colspan="4" class="empty-cell">Tidak ada ulasan yang memuat kata dari kamus pencarian.</td></tr>';
}

function highlightMatches(text, positiveMatches, negativeMatches) {
  const source = String(text ?? "");
  const lowerSource = source.toLowerCase();
  const ranges = [];

  const collectRanges = (matches, type) => {
    [...new Set(matches.map(match => String(match).toLowerCase()).filter(Boolean))].forEach(word => {
      let from = 0;
      while (from <= lowerSource.length - word.length) {
        const start = lowerSource.indexOf(word, from);
        if (start === -1) break;
        ranges.push({ start, end: start + word.length, type });
        from = start + 1;
      }
    });
  };

  collectRanges(positiveMatches, "positive");
  collectRanges(negativeMatches, "negative");
  ranges.sort((a, b) => a.start - b.start || b.end - a.end);

  const merged = [];
  ranges.forEach(range => {
    const previous = merged[merged.length - 1];
    if (!previous || range.start > previous.end) {
      merged.push({ ...range });
      return;
    }
    previous.end = Math.max(previous.end, range.end);
    if (range.type === "negative") previous.type = "negative";
  });

  let cursor = 0;
  let highlighted = "";
  merged.forEach(range => {
    highlighted += escapeHtml(source.slice(cursor, range.start));
    highlighted += `<mark class="match-${range.type}">${escapeHtml(source.slice(range.start, range.end))}</mark>`;
    cursor = range.end;
  });
  highlighted += escapeHtml(source.slice(cursor));
  return highlighted;
}

$("downloadBtn").addEventListener("click", () => {
  if (!hasAnalysis) {
    return showMessage($("analysisMessage"), "Jalankan analisis sebelum mengunduh hasil.", true);
  }
  window.location.href = "/api/download";
});

fetch("/api/status").then(response => response.json()).then(data => {
  if (data.loaded) $("datasetCount").textContent = `${data.total_reviews} data`;
}).catch(() => {});