/* Lucuxis site: header state, mobile menu, video dialog, screenshot viewer, scroll reveal. */
(function () {
  "use strict";

  var root = document.documentElement;
  var header = document.querySelector("[data-header]");

  // Solid header once the page is scrolled.
  if (header) {
    var onScroll = function () {
      header.classList.toggle("is-scrolled", window.scrollY > 8);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  }

  // Mobile menu.
  var toggle = document.querySelector("[data-menu-toggle]");
  if (header && toggle) {
    var setOpen = function (open) {
      header.classList.toggle("is-open", open);
      toggle.setAttribute("aria-expanded", String(open));
    };
    toggle.addEventListener("click", function () {
      setOpen(!header.classList.contains("is-open"));
    });
    header.querySelectorAll(".site-nav a").forEach(function (link) {
      link.addEventListener("click", function () {
        setOpen(false);
      });
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && header.classList.contains("is-open")) {
        setOpen(false);
        toggle.focus();
      }
    });
    window.matchMedia("(min-width: 961px)").addEventListener("change", function () {
      setOpen(false);
    });
  }

  var opensInNewTab = function (event) {
    return event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0;
  };

  // Dialogs close on their close button and on a click outside the content.
  document.querySelectorAll("dialog.modal").forEach(function (dialog) {
    dialog.addEventListener("click", function (event) {
      if (event.target === dialog || event.target.closest("[data-close]")) dialog.close();
    });
  });

  // YouTube videos play in a dialog; the iframe is only created after a click.
  var videoDialog = document.getElementById("video-dialog");
  var videoFrame = videoDialog && videoDialog.querySelector("[data-video-frame]");
  if (videoDialog && videoFrame && typeof videoDialog.showModal === "function") {
    document.addEventListener("click", function (event) {
      var trigger = event.target.closest("[data-youtube]");
      if (!trigger || opensInNewTab(event)) return;
      event.preventDefault();
      var iframe = document.createElement("iframe");
      iframe.src = "https://www.youtube-nocookie.com/embed/" + encodeURIComponent(trigger.dataset.youtube) +
        "?autoplay=1&rel=0&playsinline=1";
      iframe.title = trigger.dataset.title || "Video";
      iframe.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
      iframe.allowFullscreen = true;
      videoFrame.replaceChildren(iframe);
      videoDialog.showModal();
    });
    videoDialog.addEventListener("close", function () {
      videoFrame.replaceChildren();
    });
  }

  // Screenshot viewer on game pages.
  var lightbox = document.getElementById("lightbox");
  var gallery = document.querySelector("[data-gallery]");
  if (lightbox && gallery && typeof lightbox.showModal === "function") {
    var shots = Array.prototype.slice.call(gallery.querySelectorAll("a.shot"));
    var image = lightbox.querySelector("[data-lightbox-img]");
    var caption = lightbox.querySelector("[data-lightbox-caption]");
    var index = 0;
    var show = function (next) {
      index = (next + shots.length) % shots.length;
      var link = shots[index];
      image.src = link.href;
      image.alt = link.querySelector("img").alt;
      caption.textContent = index + 1 + " / " + shots.length;
    };
    shots.forEach(function (link, i) {
      link.addEventListener("click", function (event) {
        if (opensInNewTab(event)) return;
        event.preventDefault();
        show(i);
        lightbox.showModal();
      });
    });
    lightbox.querySelector("[data-prev]").addEventListener("click", function () {
      show(index - 1);
    });
    lightbox.querySelector("[data-next]").addEventListener("click", function () {
      show(index + 1);
    });
    lightbox.addEventListener("keydown", function (event) {
      if (event.key === "ArrowLeft") show(index - 1);
      if (event.key === "ArrowRight") show(index + 1);
    });
    var touchX = null;
    lightbox.addEventListener("touchstart", function (event) {
      touchX = event.touches[0].clientX;
    }, { passive: true });
    lightbox.addEventListener("touchend", function (event) {
      if (touchX === null) return;
      var distance = event.changedTouches[0].clientX - touchX;
      if (Math.abs(distance) > 40) show(index + (distance < 0 ? 1 : -1));
      touchX = null;
    });
  }

  // Fade sections in as they scroll into view (the head script adds "reveal-on").
  if (root.classList.contains("reveal-on")) {
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-in");
          observer.unobserve(entry.target);
        }
      });
    }, { rootMargin: "0px 0px -6% 0px", threshold: 0.06 });
    document.querySelectorAll(".reveal").forEach(function (element) {
      observer.observe(element);
    });
  }

  window.lucuxisReady = true;
})();
