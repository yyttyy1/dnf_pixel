import {spec,standing} from './_quay.js';
export const meta=spec('idle','Two slow tracers in a lapis groove.',true,2.4,10);
export const draw=(p,t,o)=>standing(p,t,o,false);
