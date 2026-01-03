document.addEventListener("DOMContentLoaded", function () {
  const qType = document.getElementById("id_question_type");
  const optionFields = [
    "id_option_a",
    "id_option_b",
    "id_option_c",
    "id_option_d",
  ].map(id => document.getElementById(id)).filter(Boolean);

  function toggleOptions() {
    const numeric = qType && qType.value === "NUMERICAL TYPE";
    optionFields.forEach(el => {
      if (!el) return;
      const row = el.closest(".form-row") || el.parentElement;
      if (numeric) {
        el.removeAttribute("required"); // ✅ remove browser validation
        if (row) row.style.display = "none";
      } else {
        el.setAttribute("required", "required");
        if (row) row.style.display = "";
      }
    });
  }

  if (qType) {
    qType.addEventListener("change", toggleOptions);
    toggleOptions();
  }
});
