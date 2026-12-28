import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const file = path => new URL('../site/' + path, import.meta.url);
const data = readFileSync(file('data.js'), 'utf8');
const tasks = JSON.parse(data.replace(/^const TASKS\s*=\s*/, '').replace(/;\s*$/, ''));
const ids = new Set();
const photos = new Set();
let steps = 0;

assert(tasks.length, 'Нет задач');
for (const task of tasks) {
  const { id, photo, vb, els } = task;
  assert.match(id, /^t[1-9]\d*-[АБВ]$/);
  assert(!ids.has(id), 'Повторяющийся адрес задачи ' + id);
  ids.add(id);
  assert.match(photo, /^p\d+$/);
  photos.add(photo);
  assert(vb.length === 4 && vb.every(Number.isFinite) && vb[2] > 0 && vb[3] > 0, id);
  assert(els.length && task.steps.length, id);
  for (const step of task.steps) {
    assert(step.t.trim() && step.x.trim(), 'Пустой шаг в ' + id);
    steps++;
  }
}

for (const photo of photos) {
  const jpeg = readFileSync(file('photos/' + photo + '.jpg'));
  assert.equal(jpeg.readUInt16BE(0), 0xffd8, photo);
  assert.equal(jpeg.readUInt16BE(jpeg.length - 2), 0xffd9, photo);
}

console.log(`Проверено задач — ${ids.size}, шагов — ${steps}, фотографий — ${photos.size}`);
