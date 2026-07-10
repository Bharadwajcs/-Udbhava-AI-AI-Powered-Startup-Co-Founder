/**
 * landing.js — Landing page interactions (scroll animations)
 */
document.addEventListener("DOMContentLoaded", function () {
  // Intersection Observer for scroll-triggered animations
  const observer = new IntersectionObserver(
    (entries) => entries.forEach(e => { if (e.isIntersecting) e.target.classList.add("animate-fade-up"); }),
    { threshold: 0.1, rootMargin: "0px 0px -50px 0px" }
  );

  document.querySelectorAll(".how-card, .feature-card").forEach(el => {
    el.style.opacity = "0";
    el.style.transform = "translateY(20px)";
    el.style.transition = "opacity 0.5s ease, transform 0.5s ease";
    observer.observe(el);
  });

  document.querySelectorAll(".animate-fade-up").forEach(el => {
    // Cards use their own observer; don't double-animate navbar items
    if (!el.closest(".how-card") && !el.closest(".feature-card")) return;
    el.addEventListener("animationend", function () {
      el.style.opacity = "1";
      el.style.transform = "none";
    }, { once: true });
  });

  // Smooth scroll for anchor links
  document.querySelectorAll('a[href^="#"]').forEach(a => {
    a.addEventListener("click", function (e) {
      const target = document.querySelector(this.getAttribute("href"));
      if (target) { e.preventDefault(); target.scrollIntoView({ behavior: "smooth" }); }
    });
  });
});
