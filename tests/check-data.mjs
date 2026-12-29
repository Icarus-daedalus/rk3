import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const file = path => new URL('../site/' + path, import.meta.url);
const data = readFileSync(file('data.js'), 'utf8');
const tasks = JSON.parse(data.replace(/^const TASKS\s*=\s*/, '').replace(/;\s*$/, ''));
const ids = new Set();
let steps = 0;

const tickets = 30;
assert.equal(tasks.length, tickets * 3, 'Ожидается по три задачи в каждом билете');
for (const task of tasks) {
  const { id, vb, els } = task;
  assert.match(id, /^t[1-9]\d*-[АБВ]$/);
  assert(!ids.has(id), 'Повторяющийся адрес задачи ' + id);
  ids.add(id);
  assert(vb.length === 4 && vb.every(Number.isFinite) && vb[2] > 0 && vb[3] > 0, id);
  assert(els.length && task.steps.length, id);
  for (const el of els) {
    const end = el.e ?? task.steps.length;
    assert(Number.isInteger(el.s) && Number.isInteger(end), id);
    assert(0 <= el.s && el.s < end && end <= task.steps.length, 'Ошибочный интервал в ' + id);
    if (el.t === 'p') {
      assert(el.d.trim() && !/NaN|Infinity|undefined/.test(el.d), 'Ошибка пути в ' + id);
    } else {
      assert(['t', 'd'].includes(el.t) && Number.isFinite(el.x) && Number.isFinite(el.y), id);
    }
  }
  for (const step of task.steps) {
    assert(step.t.trim() && step.x.trim(), 'Пустой шаг в ' + id);
    steps++;
  }
}

for (let n = 1; n <= tickets; n++) {
  for (const letter of 'АБВ') {
    assert(ids.has('t' + n + '-' + letter), 'Нет задачи ' + n + letter);
  }
}

console.log(`Проверено задач — ${ids.size}, шагов — ${steps}`);
