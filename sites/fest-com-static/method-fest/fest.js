const q=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)];all('[data-open]').forEach(b=>b.onclick=()=>document.getElementById(b.dataset.open).showModal());all('dialog .close').forEach(b=>b.onclick=()=>b.closest('dialog').close());

new IntersectionObserver(([e])=>q('.sticky').hidden=e.isIntersecting).observe(q('#tickets'));

// Keep the selected question under the pointer when a preceding answer closes.
document.querySelectorAll('#faq summary').forEach(summary => {
  summary.addEventListener('click', event => {
    event.preventDefault();
    const row = summary.parentElement;
    const top = summary.getBoundingClientRect().top;
    const opening = !row.open;
    if (opening) {
      document.querySelectorAll('#faq details[open]').forEach(other => { other.open = false; });
    }
    row.open = opening;
    const shift = summary.getBoundingClientRect().top - top;
    if (shift) window.scrollBy({top: shift, behavior: 'instant'});
  });
});
