import { readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

const root = process.cwd();
const tpl = readFileSync(path.join(root, 'template.html'), 'utf8');
const three = readFileSync(path.join(root, 'libs', 'three.min.js'), 'utf8');
const cannon = readFileSync(path.join(root, 'libs', 'cannon.min.js'), 'utf8');

for (const [name, src] of [['three', three], ['cannon', cannon]]) {
  if (src.toLowerCase().includes('</script')) throw new Error(name + ' contains </script');
}

const out = tpl
  .replace('/*__THREE__*/', () => three)
  .replace('/*__CANNON__*/', () => cannon);

const target = path.join(root, '..', 'CoinDozer-推币机.html');
writeFileSync(target, out, 'utf8');
console.log('built:', target, (out.length / 1024 / 1024).toFixed(2) + ' MB');
