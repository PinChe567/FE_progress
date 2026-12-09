'use strict';

// The archived filming page is a sibling checkout on the desktop.
if (location.protocol === 'file:' && /\/(?:FE data|FEDATA~\d+)\/20261209\//i.test(decodeURI(location.pathname))) {
  document.querySelectorAll('[data-prior-movies]').forEach(link => {
    link.href = '../../cclo lab material sheet/FE_progress/20261202/index.html#movies';
  });
}

function revealReportAnchor(hash) {
  if (!hash) return;
  const target = document.getElementById(hash.slice(1));
  if (!target) return;
  const paper = document.getElementById('paper-figure1-fold');
  if (target.id === 'paper-figure1') paper.open = true;
  for (let parent = target; parent && parent !== document.body; parent = parent.parentElement) {
    if (parent.tagName === 'DETAILS') parent.open = true;
  }
  if (target.id === 'methods' || paper.contains(target) || target.id === 'paper-figure1') {
    target.scrollIntoView({block:'start'});
  }
}

document.addEventListener('click', event => {
  const link = event.target.closest('a[href^="#"]');
  if (link && !event.defaultPrevented && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) {
    revealReportAnchor(link.hash);
  }
});
window.addEventListener('hashchange', () => revealReportAnchor(location.hash));
revealReportAnchor(location.hash);

const chapters = [...document.querySelectorAll('main > .report-section')];
const chapterLinks = [...document.querySelectorAll('.report-navigation a')];
function markVisibleChapter() {
  const navBottom = document.querySelector('.report-navigation').getBoundingClientRect().bottom;
  const visible = chapters.filter(section => section.getBoundingClientRect().top <= navBottom + 40);
  const current = visible.at(-1) || chapters[0];
  for (const link of chapterLinks) {
    if (link.hash === '#' + current.id) link.setAttribute('aria-current', 'location');
    else link.removeAttribute('aria-current');
  }
}
let scrollFrame = 0;
function queueChapterUpdate() {
  if (scrollFrame) return;
  scrollFrame = requestAnimationFrame(() => { scrollFrame = 0; markVisibleChapter(); });
}
window.addEventListener('scroll', queueChapterUpdate, {passive:true});
window.addEventListener('resize', queueChapterUpdate);
markVisibleChapter();

