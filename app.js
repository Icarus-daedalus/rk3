'use strict';

const $ = selector => document.querySelector(selector);
const letters = { a: 'А', b: 'Б', v: 'В' };
const tickets = new Map();
for (const item of TASKS) {
  const [id, letter] = item.id.slice(1).split('-');
  const code = Object.keys(letters).find(key => letters[key] === letter);
  if (!tickets.has(+id)) tickets.set(+id, {});
  tickets.get(+id)[code] = item;
}
const numbers = [...tickets.keys()];
let number, code, task, step;

function route(ticket, key, index = 0) {
  const tasks = tickets.get(ticket);
  return '#/' + ticket + '/' + (tasks[key] ? key : Object.keys(tasks)[0]) + '/' + (index + 1);
}

function linkTo(anchor, url, title) {
  if (url) {
    anchor.href = url;
    anchor.removeAttribute('aria-disabled');
  } else {
    anchor.removeAttribute('href');
    anchor.setAttribute('aria-disabled', 'true');
    anchor.setAttribute('role', 'link');
  }
  anchor.title = title;
  anchor.setAttribute('aria-label', title);
  return anchor;
}

function anchor(text, href, title, active) {
  const a = linkTo(document.createElement('a'), href, title);
  a.textContent = text;
  if (active) a.setAttribute('aria-current', 'page');
  return a;
}

function thumbnail(item) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', item.vb.join(' '));
  svg.setAttribute('aria-hidden', 'true');
  const last = item.steps.length - 1;
  for (const e of item.els) {
    if (e.t !== 'p' || e.s > last || last >= e.e) continue;
    const line = document.createElementNS(svg.namespaceURI, 'path');
    line.setAttribute('d', e.d);
    line.classList.add(e.c);
    svg.append(line);
  }
  return svg;
}

function buildCatalog() {
  const plurals = new Intl.PluralRules('ru');
  const count = (n, forms) => n + ' ' + forms[plurals.select(n)];
  $('#totals').textContent = [
    count(numbers.length, { one: 'билет', few: 'билета', many: 'билетов' }),
    count(TASKS.length, { one: 'задача', few: 'задачи', many: 'задач' })
  ].join(' · ');
  for (const [n, items] of tickets) {
    const card = document.createElement('section');
    const first = Object.values(items)[0];
    const heading = document.createElement('h2');
    const title = anchor(first.group, route(n, 'a'), first.group);
    title.append(thumbnail(first));
    heading.append(title);
    const links = document.createElement('div');
    for (const [key, letter] of Object.entries(letters)) {
      const url = items[key] && route(n, key);
      const label = first.group + ', задача ' + letter + (url ? '' : ' без разбора');
      links.append(anchor(letter, url, label));
    }
    card.append(heading, links);
    $('#catalog').append(card);
  }
}

function navigation() {
  $('#ticket span').textContent = task.group;
  $('#tickets').replaceChildren(...Array.from({ length: Math.max(...numbers) }, (_, index) => {
    const n = index + 1;
    const url = tickets.has(n) && route(n, code);
    return anchor(n, url, 'Билет ' + n + (url ? '' : ' без разбора'), n === number);
  }));
  $('#tasks').replaceChildren(...Object.entries(letters).map(([key, letter]) => {
    const url = tickets.get(number)[key] && route(number, key);
    const a = anchor(letter, url, 'Задача ' + letter + (url ? '' : ' без разбора'), key === code);
    const prefix = document.createElement('span');
    prefix.textContent = 'Задача';
    a.prepend(prefix);
    return a;
  }));
  for (const [id, offset, label] of [['#prevTicket', -1, 'Предыдущий билет'], ['#nextTicket', 1, 'Следующий билет']]) {
    const n = numbers[numbers.indexOf(number) + offset];
    linkTo($(id), n && route(n, code), n ? label + ' № ' + n : label);
    $(id + ' span').textContent = n ? 'Билет ' + n : '';
  }
}

function titleOf(item) {
  return item.t.replace(/^\d+\.\s*/, '');
}

function steps() {
  const last = task.steps.length - 1;
  const count = 'Шаг ' + (step + 1) + ' из ' + (last + 1);
  $('#counter').textContent = $('.full-nav span').textContent = count;
  $('#steps').replaceChildren();
  $('#contents').replaceChildren();
  task.steps.forEach((s, i) => {
    const url = route(number, code, i);
    const title = (i + 1) + '. ' + titleOf(s);
    const bar = anchor('', url, title, step === i);
    if (i < step) bar.classList.add('complete');
    $('#steps').append(bar);
    const item = anchor(titleOf(s), url, title, step === i);
    const n = document.createElement('span');
    n.textContent = i + 1;
    item.prepend(n);
    $('#contents').append(item);
  });
  const jump = step === last ? 'К условию' : 'К ответу';
  linkTo($('#jump'), route(number, code, step === last ? 0 : last), jump).textContent = jump;
  linkTo($('#prev'), step > 0 && route(number, code, step - 1), 'Назад (←)');
  const next = $('#next');
  if (step < last) {
    linkTo(next, route(number, code, step + 1), 'Далее (→)');
    $('#next span').textContent = 'Далее';
  } else {
    const nextTask = TASKS[TASKS.indexOf(task) + 1];
    let label = 'К началу';
    let url = route(number, code);
    if (nextTask) {
      const [id, letter] = nextTask.id.slice(1).split('-');
      const key = Object.keys(letters).find(k => letters[k] === letter);
      url = route(+id, key);
      label = +id === number ? nextTask.title : nextTask.group;
    }
    linkTo(next, url, label);
    $('#next span').textContent = label;
  }
  $('#fullPrev').disabled = step === 0;
  $('#fullNext').disabled = step === last;
}

function showText() {
  const s = task.steps[step];
  $('#title').textContent = titleOf(s);
  document.title = [task.group, task.title, titleOf(s), 'РК 3'].join(' · ');
  // Step HTML contains only the reviewed formatting tags from the local data file.
  const text = $('#description');
  text.innerHTML = step === 0 ? s.x.replace(/^<b>Билет \d+, задача [АБВ]\.<\/b> /, '') : s.x;
  if (step === 0) {
    const note = text.querySelector('i');
    if (note) {
      const block = document.createElement('div');
      block.className = 'note';
      block.innerHTML = '<svg class="icon" aria-hidden="true"><use href="#i-info"/></svg><span></span>';
      block.lastChild.textContent = note.textContent;
      if (note.previousSibling?.nodeName === 'BR') note.previousSibling.remove();
      note.replaceWith(block);
    }
  }
  $('article').scrollTop = 0;
}

function draw() {
  const svg = $('#drawing');
  svg.classList.toggle('overview', step < 2);
  svg.classList.toggle('answer', step === task.steps.length - 1);
  svg.setAttribute('viewBox', task.vb.join(' '));
  svg.setAttribute('aria-label', [task.group, task.title, titleOf(task.steps[step])].join(', '));
  const parts = document.createDocumentFragment();
  for (const e of task.els) {
    if (e.s > step || step >= e.e) continue;
    const node = document.createElementNS(svg.namespaceURI, { p: 'path', t: 'text', d: 'circle' }[e.t]);
    node.classList.add(e.c);
    if (e.h && e.s === step && step < task.steps.length - 1) node.classList.add('h');
    if (e.t === 'p') {
      node.setAttribute('d', e.d);
    } else if (e.t === 'd') {
      node.setAttribute('cx', e.x);
      node.setAttribute('cy', e.y);
      node.setAttribute('r', e.c === 'kdot' ? .75 : .55);
    } else {
      node.setAttribute('x', e.x);
      node.setAttribute('y', e.y);
      node.setAttribute('text-anchor', e.a || 'middle');
      node.style.setProperty('--label', e.z || 3.5);
      node.textContent = e.v;
    }
    parts.append(node);
  }
  svg.replaceChildren(parts);
}

function render() {
  const [, id, key, index] = location.hash.split('/');
  const home = !tickets.has(+id);
  closePopup();
  if (home && document.body.classList.contains('expanded')) collapseBoard();
  $('#home').hidden = !home;
  $('#viewer').hidden = home;
  $('#share').hidden = home;
  if (home) {
    if (!$('#catalog').childElementCount) buildCatalog();
    if (location.hash && location.hash !== '#/') history.replaceState(null, '', '#/');
    document.title = 'Все билеты · Начертательная геометрия · РК 3';
    task = null;
    window.scrollTo(0, 0);
    return;
  }
  const oldTask = task;
  const focusedNav = document.activeElement?.closest('#tasks, #steps');
  number = +id;
  const tasks = tickets.get(number);
  code = Object.hasOwn(tasks, key) ? key : Object.keys(tasks)[0];
  task = tasks[code];
  step = Number.isInteger(+index) ? Math.min(task.steps.length - 1, Math.max(0, +index - 1)) : 0;
  const url = route(number, code, step);
  if (location.hash !== url) history.replaceState(null, '', url);
  if (task !== oldTask) {
    navigation();
    magnify(0);
  }
  steps();
  showText();
  draw();
  focusedNav?.querySelector('[aria-current]')?.focus({ preventScroll: true });
  if (!document.body.classList.contains('expanded')) window.scrollTo(0, 0);
}

// A single popup can be open at a time. Esc returns focus to its trigger.
let opened;
function closePopup(restore = false) {
  if (!opened) return;
  const { button, panel } = opened;
  panel.hidden = true;
  button.setAttribute('aria-expanded', 'false');
  if (restore) button.focus({ preventScroll: true });
  opened = null;
}
for (const button of document.querySelectorAll('button[aria-controls]')) {
  const panel = document.getElementById(button.getAttribute('aria-controls'));
  button.addEventListener('click', () => {
    const opening = panel.hidden;
    closePopup();
    if (!opening) return;
    opened = { button, panel };
    button.setAttribute('aria-expanded', 'true');
    panel.hidden = false;
    const current = panel.querySelector('[aria-current],button');
    current.focus({ preventScroll: true });
    panel.scrollTop = current.offsetTop - panel.clientHeight / 2;
  });
}
document.addEventListener('click', e => {
  if (opened && !opened.button.contains(e.target) &&
      (!opened.panel.contains(e.target) || e.target.closest('a[href],button'))) closePopup(true);
});
document.addEventListener('focusin', e => {
  if (opened && !opened.button.contains(e.target) && !opened.panel.contains(e.target)) closePopup();
});

const viewport = $('#viewport');
const scales = [1, 1.25, 1.5, 2, 2.5, 3, 4, 5];
let zoom = 0;
function magnify(value, x = viewport.clientWidth / 2, y = viewport.clientHeight / 2) {
  const dx = (viewport.scrollLeft + x) / viewport.scrollWidth;
  const dy = (viewport.scrollTop + y) / viewport.scrollHeight;
  zoom = Math.max(0, Math.min(scales.length - 1, value));
  $('#scale').textContent = scales[zoom] * 100 + '%';
  $('#zoomOut').disabled = zoom === 0;
  $('#zoomIn').disabled = zoom === scales.length - 1;
  $('#paper').style.width = $('#paper').style.height = scales[zoom] * 100 + '%';
  viewport.classList.toggle('enlarged', zoom !== 0);
  viewport.scrollLeft = viewport.scrollWidth * dx - x;
  viewport.scrollTop = viewport.scrollHeight * dy - y;
}
$('#zoomIn').onclick = () => magnify(zoom + 1);
$('#zoomOut').onclick = () => magnify(zoom - 1);
$('#scale').onclick = () => magnify(0);
let drag;
viewport.addEventListener('pointerdown', e => {
  if (e.pointerType !== 'mouse' || !zoom || e.button !== 0) return;
  drag = { x: e.clientX, y: e.clientY, left: viewport.scrollLeft, top: viewport.scrollTop };
  viewport.setPointerCapture(e.pointerId);
});
viewport.addEventListener('pointermove', e => {
  if (!drag) return;
  const x = drag.x - e.clientX;
  const y = drag.y - e.clientY;
  if (Math.hypot(x, y) > 4) {
    drag.moved = true;
    viewport.classList.add('dragging');
  }
  viewport.scrollTo(drag.left + x, drag.top + y);
});
viewport.addEventListener('lostpointercapture', () => {
  viewport.classList.remove('dragging');
  if (drag?.moved) viewport.addEventListener('click', e => e.stopImmediatePropagation(), { capture: true, once: true });
  drag = null;
});
viewport.addEventListener('click', e => {
  if (opened) return;
  magnify(zoom ? 0 : 4, e.offsetX - viewport.scrollLeft, e.offsetY - viewport.scrollTop);
});

const board = $('#board');
const expand = $('#expand');

function setExpanded(expanded) {
  closePopup();
  document.body.classList.toggle('expanded', expanded);
  for (const selector of ['header', '.navigation', '#solution']) $(selector).inert = expanded;
  $('.full-nav').hidden = !expanded;
  const label = expanded ? 'Свернуть' : 'Полный экран';
  expand.title = expanded ? 'Свернуть (Esc)' : label;
  $('#expand span').textContent = label;
  $('#expand use').setAttribute('href', expanded ? '#i-close' : '#i-open');
  magnify(0);
  expand.focus({ preventScroll: true });
}

function collapseBoard() {
  setExpanded(false);
  if (document.fullscreenElement === board) document.exitFullscreen().catch(() => {});
}

expand.onclick = async () => {
  if (document.body.classList.contains('expanded')) return collapseBoard();
  setExpanded(true);
  // Keep the viewport-sized layout on phones without element fullscreen support.
  if (!document.fullscreenEnabled || !board.requestFullscreen) return;
  try {
    await board.requestFullscreen({ navigationUI: 'hide' });
  } catch {
    // The browser can decline fullscreen, e.g. inside an embedded viewer.
    return;
  }
  // The user may have closed the drawing while the browser was switching modes.
  if (!document.body.classList.contains('expanded') && document.fullscreenElement === board) {
    await document.exitFullscreen().catch(() => {});
  }
};

document.addEventListener('fullscreenchange', () => {
  if (!document.fullscreenElement && document.body.classList.contains('expanded')) {
    setExpanded(false);
  }
});

function move(by) {
  if (task.steps[step + by]) location.hash = route(number, code, step + by);
}
$('#fullPrev').onclick = () => move(-1);
$('#fullNext').onclick = () => move(1);
document.addEventListener('keydown', e => {
  if (!task || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return;
  if (e.key === 'Escape') {
    if (opened) closePopup(true);
    else if (document.body.classList.contains('expanded')) collapseBoard();
    return;
  }
  if (opened) return;
  if (e.target === viewport && (e.key === 'Enter' || e.key === ' ')) {
    e.preventDefault();
    magnify(zoom ? 0 : 4);
  }
  if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
    e.preventDefault();
    move(e.key === 'ArrowRight' ? 1 : -1);
  }
});
let shareTimer;
$('#share').onclick = async () => {
  try {
    await navigator.clipboard.writeText(location.href);
    $('#share').classList.add('success');
    $('#share use').setAttribute('href', '#i-check');
    $('#share span').textContent = 'Скопировано';
    $('#status').textContent = 'Ссылка скопирована';
    clearTimeout(shareTimer);
    shareTimer = setTimeout(() => {
      $('#share').classList.remove('success');
      $('#share use').setAttribute('href', '#i-link');
      $('#share span').textContent = 'Поделиться';
      $('#status').textContent = '';
    }, 2000);
  } catch {
    window.prompt('Скопируйте ссылку на шаг', location.href);
  }
};

history.scrollRestoration = 'manual';
window.addEventListener('hashchange', render);
render();
