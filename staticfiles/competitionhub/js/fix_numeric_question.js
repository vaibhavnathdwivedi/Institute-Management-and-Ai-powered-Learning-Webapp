document.addEventListener("DOMContentLoaded", function () {
  const typeSelect = document.getElementById("id_question_type");
  const optionFields = [
    "id_option_a",
    "id_option_b",
    "id_option_c",
    "id_option_d",
  ].map(id => document.getElementById(id)).filter(Boolean);

  function toggleFields() {
    const isNumeric = typeSelect && typeSelect.value === "NUMERICAL TYPE";

    optionFields.forEach(el => {
      if (!el) return;
      const wrapper = el.closest(".form-row") || el.parentElement;

      if (isNumeric) {
        el.removeAttribute("required");
        el.value = "";
        if (wrapper) wrapper.style.display = "none";
      } else {
        el.setAttribute("required", "required");
        if (wrapper) wrapper.style.display = "";
      }
    });
  }

  if (typeSelect) {
    typeSelect.addEventListener("change", toggleFields);
    toggleFields(); // run on page load
  }
});
