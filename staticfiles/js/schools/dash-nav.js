document.addEventListener("DOMContentLoaded", () => {
  const buttons = document.querySelectorAll(".sidebar-button");
  const sections = document.querySelectorAll(".content-section");
  const sidebar = document.querySelector(".tdb-sidebar");
  const backdrop = document.querySelector(".tdb-sidebar-backdrop");
  const content = document.querySelector(".tdb-content");
  const desktopMq = window.matchMedia("(min-width: 992px)");

  if (!sections.length) {
    return;
  }

  const hasButtons = buttons.length > 0;

  const normalize = (key = "") =>
    key.startsWith("section-") ? key : `section-${key}`;

  const revealSection = (className) => {
    let matched = false;

    sections.forEach((section, index) => {
      const shouldShow = section.classList.contains(className);
      section.hidden = !shouldShow;

      if (shouldShow) {
        matched = true;
        section.dispatchEvent(new Event("section-shown"));
      }
    });

    if (!matched && sections.length) {
      sections.forEach((section, index) => {
        const shouldShow = index === 0;
        section.hidden = !shouldShow;
        if (shouldShow) {
          section.dispatchEvent(new Event("section-shown"));
        }
      });
    }
  };

  const updateButtons = (className) => {
    buttons.forEach((button) => {
      const isActive = button.dataset.target === className;
      button.classList.toggle("active", isActive);
      if (isActive) {
        button.setAttribute("aria-current", "page");
        button.setAttribute("aria-expanded", "true");
      } else {
        button.removeAttribute("aria-current");
        button.setAttribute("aria-expanded", "false");
      }
    });
  };

  const scrollContentToTop = () => {
    if (content && typeof content.scrollTo === "function") {
      content.scrollTo({ top: 0, behavior: "smooth" });
    } else {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  };

  const closeSidebarForMobile = () => {
    if (desktopMq.matches) {
      return;
    }
    sidebar?.classList.remove("open");
    if (backdrop) {
      backdrop.hidden = true;
    }
    document.body?.classList.remove("tdb-sidebar-open");
  };

  const showSection = (key, triggerNativeClick = true) => {
    const className = normalize(key);
    revealSection(className);
    updateButtons(className);

    if (triggerNativeClick) {
      const button = document.querySelector(
        `.sidebar-button[data-target="${className}"]`
      );
      if (button) {
        button.dispatchEvent(new MouseEvent("click", { bubbles: true }));
      }
    }
  };

  if (hasButtons) {
    buttons.forEach((button) => {
      if (!button.hasAttribute("aria-expanded")) {
        button.setAttribute("aria-expanded", "false");
      }

      button.addEventListener("click", (event) => {
        event.preventDefault();
        const key = button.dataset.target;
        if (!key) {
          return;
        }

        showSection(key, false);

        const url = new URL(window.location);
        url.searchParams.set("section", key.replace("section-", ""));
        history.replaceState(null, "", url);

        scrollContentToTop();
        closeSidebarForMobile();
      });
    });
  }

  const quickLinks = document.querySelectorAll("[data-section-jump]");
  if (quickLinks.length) {
    quickLinks.forEach((link) => {
      link.addEventListener("click", (event) => {
        event.preventDefault();
        const rawKey = link.dataset.sectionJump || "";
        const className = normalize(rawKey);
        if (!rawKey) {
          return;
        }

        const sidebarTarget = document.querySelector(
          `.sidebar-button[data-target="${className}"]`
        );

        if (sidebarTarget) {
          sidebarTarget.dispatchEvent(
            new MouseEvent("click", { bubbles: true })
          );
        } else {
          showSection(className, false);
          scrollContentToTop();
          closeSidebarForMobile();
        }

        const url = new URL(window.location);
        url.searchParams.set("section", className.replace("section-", ""));
        history.replaceState(null, "", url);
      });
    });
  }

  const params = new URLSearchParams(window.location.search);
  const targetKey =
    params.get("section") ||
    (window.location.hash ? window.location.hash.slice(1) : null);

  if (targetKey) {
    showSection(targetKey, hasButtons);
  } else if (hasButtons) {
    const first = buttons[0]?.dataset.target;
    if (first) {
      showSection(first, true);
    }
  } else {
    sections.forEach((section, index) => {
      const shouldShow = index === 0;
      section.hidden = !shouldShow;
      if (shouldShow) {
        section.dispatchEvent(new Event("section-shown"));
      }
    });
  }
});
