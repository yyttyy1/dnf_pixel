import {mkdirSync,writeFileSync,readFileSync} from 'node:fs';
import {render,lengths} from './score.mjs';

const check = process.argv.includes('--check');
for(const style of 'abc') {
  const dir = new URL(`../../../../tmp/p4-foleyaction/${style}/`,import.meta.url);
  if(!check) mkdirSync(dir,{recursive:true});
  for(const key of Object.keys(lengths)) {
    const audio = render(style,key), path = new URL(`${key}.wav`,dir);
    if(check) {
      if(!audio.equals(readFileSync(path))) throw Error(`Not identical: ${path}`);
    } else writeFileSync(path,audio);
  }
  console.log(`${style}: ${check?'verified':'wrote'} ${Object.keys(lengths).length} files`);
}
