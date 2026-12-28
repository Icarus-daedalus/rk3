import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const file = path => new URL('../site/' + path, import.meta.url);
const data = readFileSync(file('data.js'), 'utf8');
const tasks = JSON.parse(data.replace(/^const TASKS\s*=\s*/, '').replace(/;\s*$/, ''));
const ids = new Set();
let steps = 0;

assert(tasks.length, 'Нет задач');
for (const task of tasks) {
  const { id, vb, els } = task;
  assert.match(id, /^t[1-9]\d*-[АБВ]$/);
  assert(!ids.has(id), 'Повторяющийся адрес задачи ' + id);
  ids.add(id);
  assert(vb.length === 4 && vb.every(Number.isFinite) && vb[2] > 0 && vb[3] > 0, id);
  assert(els.length && task.steps.length, id);
  for (const step of task.steps) {
    assert(step.t.trim() && step.x.trim(), 'Пустой шаг в ' + id);
    steps++;
  }
}

console.log(`Проверено задач — ${ids.size}, шагов — ${steps}`);
