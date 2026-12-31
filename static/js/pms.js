/*
 * Prison Management System - interface behaviour.
 * JavaScript only improves the interface. All saving, searching and deleting
 * is done by Django on the server.
 */
(function () {
  'use strict';

  /* 1. Mobile sidebar ---------------------------------------------------- */
  var body = document.body;
  var openBtn = document.getElementById('sidebarOpen');
  var backdrop = document.getElementById('sidebarBackdrop');
  function setSidebar(open) {
    body.classList.toggle('sidebar-open', open);
    if (openBtn) openBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
  }
  if (openBtn) openBtn.addEventListener('click', function () { setSidebar(!body.classList.contains('sidebar-open')); });
  if (backdrop) backdrop.addEventListener('click', function () { setSidebar(false); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') setSidebar(false); });

  /* 2. Toast notifications (Django "messages") ------------------------------ */
  document.querySelectorAll('.toast').forEach(function (el) {
    new bootstrap.Toast(el, { delay: 5000 }).show();
  });

  /* 3. Delete confirmation modal --------------------------------------------
     Any element with data-delete-url and data-delete-name opens the modal.
     Confirming submits a POST form to that URL - nothing is deleted by a click alone. */
  var modalEl = document.getElementById('deleteModal');
  if (modalEl) {
    var modal = new bootstrap.Modal(modalEl);
    var form = document.getElementById('deleteForm');
    var nameEl = document.getElementById('deleteName');
    var extraEl = document.getElementById('deleteExtra');
    var nextEl = document.getElementById('deleteNext');
    document.addEventListener('click', function (e) {
      var trigger = e.target.closest('[data-delete-url]');
      if (!trigger) return;
      e.preventDefault();
      form.action = trigger.dataset.deleteUrl;
      nameEl.textContent = trigger.dataset.deleteName || 'this record';
      extraEl.textContent = trigger.dataset.deleteExtra || '';
      extraEl.classList.toggle('d-none', !trigger.dataset.deleteExtra);
      nextEl.value = trigger.dataset.deleteNext || '';
      modal.show();
    });
  }

  /* 4. Prisoner list: tick a row, then "View Details" ----------------------- */
  var viewBtn = document.getElementById('viewDetailsBtn');
  var checks = document.querySelectorAll('.row-select');
  if (viewBtn && checks.length) {
    checks.forEach(function (box) {
      box.addEventListener('change', function () {
        checks.forEach(function (other) {
          if (other !== box) {
            other.checked = false;
            other.closest('tr').classList.remove('is-selected');
          }
        });
        box.closest('tr').classList.toggle('is-selected', box.checked);
        if (box.checked) {
          viewBtn.href = box.dataset.detailUrl;
          viewBtn.classList.remove('disabled');
          viewBtn.removeAttribute('aria-disabled');
        } else {
          viewBtn.removeAttribute('href');
          viewBtn.classList.add('disabled');
          viewBtn.setAttribute('aria-disabled', 'true');
        }
      });
    });
  }

  /* 5. Filters: reload the list as soon as a drop-down changes ----------------- */
  document.querySelectorAll('[data-autosubmit]').forEach(function (el) {
    el.addEventListener('change', function () { el.form.submit(); });
  });

  /* 6. Form validation feedback -----------------------------------------------
     Shows a red message under each invalid field before the form is sent. */
  document.querySelectorAll('form[data-validate]').forEach(function (formEl) {
    function feedbackFor(field) {
      var box = field.parentElement.querySelector('.js-feedback');
      if (!box) {
        box = document.createElement('div');
        box.className = 'invalid-feedback js-feedback';
        field.insertAdjacentElement('afterend', box);
      }
      return box;
    }
    function check(field) {
      if (field.disabled || !field.willValidate) return true;
      if (field.checkValidity()) {
        field.classList.remove('is-invalid');
        var old = field.parentElement.querySelector('.js-feedback');
        if (old) old.remove();
        return true;
      }
      field.classList.add('is-invalid');
      feedbackFor(field).textContent = field.validationMessage;
      return false;
    }
    formEl.setAttribute('novalidate', '');
    formEl.addEventListener('submit', function (e) {
      var firstBad = null;
      formEl.querySelectorAll('input, select, textarea').forEach(function (field) {
        if (!check(field) && !firstBad) firstBad = field;
      });
      if (firstBad) {
        e.preventDefault();
        firstBad.focus();
        firstBad.scrollIntoView({ block: 'center', behavior: 'smooth' });
      }
    });
    formEl.addEventListener('input', function (e) {
      if (e.target.classList && e.target.classList.contains('is-invalid')) check(e.target);
    });
  });

  /* 7. Photo preview ------------------------------------------------------------- */
  var photoInput = document.getElementById('id_photo');
  var preview = document.getElementById('photoPreview');
  if (photoInput && preview) {
    photoInput.addEventListener('change', function () {
      var file = photoInput.files && photoInput.files[0];
      if (!file) return;
      if (file.size > 3 * 1024 * 1024) {
        photoInput.value = '';
        alert('That photo is larger than 3 MB. Please choose a smaller image.');
        return;
      }
      var reader = new FileReader();
      reader.onload = function (ev) {
        preview.innerHTML = '';
        var img = document.createElement('img');
        img.src = ev.target.result;
        img.alt = 'Selected photo preview';
        img.style.cssText = 'width:100%;height:100%;object-fit:cover';
        preview.appendChild(img);
        preview.classList.add('has-image');
        var remove = document.getElementById('id_remove_photo');
        if (remove) remove.checked = false;
      };
      reader.readAsDataURL(file);
    });
  }
})();
