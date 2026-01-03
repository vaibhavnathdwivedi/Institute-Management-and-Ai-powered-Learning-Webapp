// Simple chart helpers for dashboards
(function() {
  const charts = {};

  function destroyIfExists(id) {
    if (charts[id]) {
      charts[id].destroy();
      delete charts[id];
    }
  }

  function renderLineChart(id, labels, data) {
    const ctx = document.getElementById(id);
    if (!ctx) return;
    if (!Array.isArray(labels) || !Array.isArray(data)) {
      ctx.parentElement && (ctx.parentElement.style.display = 'none');
      return;
    }
    if (labels.length === 0 || data.length === 0) {
      labels = ['No Data'];
      data = [0];
    }
    destroyIfExists(id);
    charts[id] = new Chart(ctx, {
      type: 'line',
      data: {
        labels,
        datasets: [{
          label: 'Score %',
          data,
          borderColor: '#4F46E5',
          backgroundColor: 'rgba(79,70,229,0.15)',
          fill: true,
          tension: 0.3,
        }]
      },
      options: {
        responsive: true,
        plugins: { legend: { display: false } },
        scales: { y: { min: 0, max: 100, ticks: { stepSize: 20 } } }
      }
    });
    // Force a resize in case canvas was hidden during initial render
    setTimeout(() => window.dispatchEvent(new Event('resize')), 50);
  }

  function renderBarChart(id, labels, data) {
    const ctx = document.getElementById(id);
    if (!ctx) return;
    if (!Array.isArray(labels)) {
      ctx.parentElement && (ctx.parentElement.style.display = 'none');
      return;
    }
    if (labels.length === 0) {
      labels = ['No Data'];
      data = [0];
    }
    destroyIfExists(id);
    charts[id] = new Chart(ctx, {
      type: 'bar',
      data: {
        labels,
        datasets: [{
          label: 'Accuracy %',
          data,
          backgroundColor: '#10B981'
        }]
      },
      options: {
        responsive: true,
        plugins: { legend: { display: false } },
        scales: { y: { min: 0, max: 100, ticks: { stepSize: 20 } } }
      }
    });
    setTimeout(() => window.dispatchEvent(new Event('resize')), 50);
  }

  // Expose minimal API
  window.THTCharts = {
    renderStudentCharts: function(ctxData) {
      if (!ctxData) return;
      const trendLabels = (ctxData.trend_data || []).map(d => d.date);
      const trendScores = (ctxData.trend_data || []).map(d => d.score_percent);
      renderLineChart('sdb-trend-chart', trendLabels, trendScores);

      const subjLabels = Object.keys(ctxData.subject_breakdown || {});
      const subjVals = subjLabels.map(k => ctxData.subject_breakdown[k] || 0);
      renderBarChart('sdb-subject-chart', subjLabels, subjVals);

      const qtLabels = Object.keys(ctxData.question_type_breakdown || {});
      const qtVals = qtLabels.map(k => ctxData.question_type_breakdown[k] || 0);
      renderBarChart('sdb-qtype-chart', qtLabels, qtVals);
    },
    renderTeacherCharts: function(apiData) {
      if (!apiData) return;
      const trendLabels = (apiData.trend_data || []).map(d => d.date);
      const trendScores = (apiData.trend_data || []).map(d => d.score_percent);
      renderLineChart('pt-trend-chart', trendLabels, trendScores);

      const subjLabels = Object.keys(apiData.subject_breakdown || {});
      const subjVals = subjLabels.map(k => apiData.subject_breakdown[k] || 0);
      renderBarChart('pt-subject-chart', subjLabels, subjVals);

      const qtLabels = Object.keys(apiData.question_type_breakdown || {});
      const qtVals = qtLabels.map(k => apiData.question_type_breakdown[k] || 0);
      renderBarChart('pt-qtype-chart', qtLabels, qtVals);
    }
  };
})();


