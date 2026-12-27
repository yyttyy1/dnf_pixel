// Red Iron Afterglow. Original melodies, harmony, rhythm, arrangement.
// Pitches C..B = octave 4, c..b = 5. # sharp, - flat, comma lower; numbers count eighth notes.
export const scores={};
scores.town={bpm:84,space:1.64,swing:.04,
 ch:'GM D2 Em7 C6 Am7 Bm7 CM Ds',
 song:'B2Ad3BA|F#3A2.D2|G2Bde2d2|A2G3.EG|c2Be3dc|d2A2B2F#A|Gce2g2ed|A3G2F#GA',
 mix:[.221,0,.083,.074],pick:'steel',pluck:.119,vol:.276,voices:['keys','flute'],answers:'bell',
 bass:'b.......f...o...|b.....o...f...t.',gtr:'',k:'k.........K.....|k.....K.........',
 s:'....r.......r...|....r.......r..g',h:'..a...a...a...a.|..a...a...a.a.a.',arp:'..1.2...3.2...1.|0...2.3...1.....'
};
scores.quay={bpm:93,beats:3,space:1.58,swing:.071,
 ch:'Dm7 C6 B-M A7 Dm7 G6 Em7 A7 B-M C Dm7 A7',
 song:'.AD2EF|G2.AGE|D3.FA|C#3.EG|A2dc2A|B2.GAB|d2B2AG|A3.E2|FD2.A2|Ge2.d2|A2FD2E|C#2EA2G',
 mix:[.253,0,.075,.06],pick:'keys',pluck:.149,vol:.245,voices:['reed','steel'],double:'keys',
 bass:'b.......f...|b...o...f...',gtr:'',k:'k...........|k.....K.....',s:'....r.......|....r....g..',h:'..a...a...a.|..a...a.a.a.',arp:'0...13..2...|..1.2...31..'
};
scores.field1={bpm:132,
 ch:'A2 A D E F#m7 D Bm7 E A E F#m7 C#m7 D A Bm7 Es',
 song:'A2EB2A.c#|e3c#2.AB|d2A2.F#AB|B3.G#2AB|c#2ec#A2F#A|d2.F#A3B|A2F#2BAdc#|B3.E2F#G#|e3c#2ABc#|B2G#e3dB|c#2Af#3ec#|G#2BE2.G#B|d2e.f#2ed|c#3A2.EF#|B2F#Ad2Bc#|B2E2.ABE',
 mix:[.404,.121,.062,0],pick:'steel',pluck:.142,vol:.271,voices:['pulse','brass'],double:'reed',
 bass:'b...b.f...o.f...|b..ob...f...o.f.',gtr:'p.....q...r...q.|p...q.q...p.....',
 k:'k.....K.k...K...|k..K..k...k...K.',s:'....s.......s...|....s..g....s...',
 h:'h.x.h.x.h.x.h.o.|h.x.h.x.h.x.h.x.',arp:'..2...3.4...31..|..1.2...4...2...'
};
scores.field2={bpm:117,space:.85,
 ch:'Em Em F D Em C Am B7 Em G F Em Am C B7 B7',
 song:'.BEB2.G2|.EB3AGF#|F2CF2.A2|F#2D2.A2D|EB,EG2B2E|G2.c3BG|A2E2C2.E|F#3.D#2F#A|B2eB3.G|d2BG2.DG|A.cA2GF2|EB,G3.E2|A2ce2.cA|G2EGc2BG|F#2.B2AD#2|B,2.F#D#2.B,',
 mix:[.515,.157,.056,0],pick:'marimba',pluck:.17,vol:.262,voices:['brass','reed'],double:'pulse',
 bass:'b..b..o.b...f.o.|b..b..o.b.b...g.',gtr:'r..q..p...q.q...|q..q..p...q...r.',
 k:'k..K..k.k...K...|k..K..k.k.k...K.',s:'....l...s....g..|....m...s..g..l.',
 h:'h...x.h...x.h.x.|h..xh...h.x...o.',arp:'..1..23....013..|..1...0...3..21.'
};
scores.field3={bpm:121,beats:3,space:1.53,
 ch:'Bm7 G6 D A Em7 F#m7 GM F#7 Bm7 D GM Em7 A GM Em7 F#7',
 song:'F#2B2.c#|d2BG2A|F#2.Ade|c#2A3E|GB2e2d|c#3.A2|G2dB2A|A#3.C#2|B2df#2e|d2.A2F#|B2AGd2|e3dBG|Ac#2ec#A|G2B2dB|G2EB2G|F#2C#A#2F#',
 mix:[.372,.088,.079,.025],pick:'keys',pluck:.17,vol:.245,voices:['flute','reed'],answers:'bell',echo:.268,
 bass:'b..f..o..f..|b.....f..o..',gtr:'p.....r..q..|p........q..',
 k:'k..K.....k..|k....K...k..',s:'......s....g|......s.....',h:'r.xh.xr.xh.x|r.xr..h.xo..',arp:'01.3..42.1..|0.132.4.2.1.'
};
scores.field4={bpm:138,space:1.34,
 ch:'Cm7 A-M E- G7 Cm B- Fm7 G7 A-M B- Cm G7 Fm7 A-M Gs G7',
 song:'G2.c2G2E-|A-2.c2E-2F|G2B-2e-2dB-|B2G2.DFG|c3G2.E-F|F2B-3.d2|c2A-2FGcA-|B2.G2DFB|e-2.c2A-2F|d2.B-2F2G|G2ce-g2e-d|B2G3.DG|A-2c2f2e-c|e-2c2.A-cG|F2G3.cB-|B2DG2FdB',
 mix:[.43,.12,.083,0],pick:'bell',pluck:.132,vol:.264,voices:['string','brass'],double:'string',
 bass:'b...o.b...f.b.o.|b.f.b...o.f.b...',gtr:'p...r...q.q.p...|p.q...r...p...q.',
 k:'k...K.k.k...K.k.|k.K...k...k...K.',s:'....s.......s.g.|....s..g....s...',
 h:'h.x.h.x.h.x.h.x.|h.x.o...h.x.o...',arp:'0.......3.....2.|..3...2.0.......'
};
scores.boss={bpm:156,space:.9,
 ch:'Dm Dm B- C Dm F Gm A7 Dm C B- A7 Gm Dm B- A7',
 song:'D2.AFD2E|F2.AdcAF|B-3F2.DF|G2E2.cAG|A2DA2df2|e2cA2.FA|B-2Gd2B-GF|E2C#EA2.E|d3A2FAd|c2G2EGc2|B-2Fd2B-AF|C#2EA2.GE|G2B-2dg2f|A2dA2.FD|F2B-d2cAF|E3C#2.AG',
 mix:[.511,.164,.047,0],pick:'steel',pluck:.131,vol:.288,voices:['reed','pulse'],double:'brass',
 bass:'b.b.f.b.b.o.b.f.|b.b.f.o.b.b...f.',gtr:'q.q.r.q.q.q.p...|q.q.r.p...q.q.r.',
 k:'k.K...k.k.K...k.|k...K.k.k...k.K.',s:'....s.......s..g|....s.g.....s...',
 h:'h.x.h.x.o.x.h.x.|h.x.o...h.x.h.o.',arp:'....3.2.....31..|..1...3.4.......'
};
scores.finale={bpm:143,space:1.22,
 ch:'Fm G-M Fm E-m D-M B-m C C7 Fm A- D-M C B-m G- Cs C7',
 song:'F3.G-F2C|G-3D-2.B-2|A-2C2F2.A-|G-2B-2F2E-2|D-2A-c3.A-|F2B-d-2FB-A-|G2.c3.G|E3C2.EG|f3.c2A-B-|e-3.cA-GE-|A-2f2d-2A-F|G3Ec2.G|d-2.f2d-cB-|B-3G-2.FD-|C2G2c2GF|E2.C2EGB-',
 mix:[.52,.176,.102,0],pick:'bell',pluck:.096,vol:.29,voices:['brass','string'],double:'brass',
 bass:'b..b..o.b..b..o.|b..o..b.b.b.b.f.',gtr:'p..r..p...q.q.q.|r..q..p.p.....q.',
 k:'k..k..k...K.k.K.|k..K..k.k...k.K.',s:'......g.s....l..|....i...s.....m.',
 h:'r..h..r.h.h.h.x.|r..h..r.h.x.o...',arp:'3...........0...|......2...0.....'
};
scores.echo={bpm:129,space:1.07,swing:.037,
 ch:'F#m7 E D C#7 F#m A Bm C#7 D E F#m7 C#m D Bm7 C#7 C#7',
 song:'.C#F#A2C#2E|.EG#B2.G#2|AF#2.D2F#A|G#2C#2.G#BA|C#2F#c#2AF#E|A3E2.AB|F#B2d2.BA|G#2F2C#3E|AF#2Ad3A|BG#2Be2.B|c#3A2F#2A|G#2C#2EG#BG#|F#A2dc#2AF#|D2F#B2.AB|c#3.G#2FC#|G#2.C#F2.G#',
 mix:[.463,.109,.064,.03],pick:'keys',pluck:.153,vol:.246,voices:['reed','pulse'],answers:'steel',echo:.27,
 bass:'b..o..b.f..o..b.|b..o..b...f.b.o.',gtr:'...r..q...r...q.|...q..r...r.q...',
 k:'k..K..k...k...K.|k.....k.k..K..k.',s:'....s..g....s...|.g..s.......s...',
 h:'h.xx..o.h.x..xh.|h.xh..o.h.xx..o.',arp:'01..2...3..2..1.|..1...2.3...23..'
};
scores.mist={bpm:98,beats:3,space:1.77,
 ch:'Em7 C D Bm7 Am7 Em F#x B7 Em G D Am7 CM Bm Em B7',
 song:'.EG2.B|c3.GE|F#2A2dA|B3.F#A|c2A2GE|B2G2F#E|A2F#EC2|D#3.F#2|B2Ge2d|B2.GAB|A2d2F#A|c3.AE|G2Bc2e|d2BF#2A|G3.EF#|D#2B,2.F#',
 mix:[.32,.047,.085,.048],pick:'marimba',pluck:.172,vol:.242,voices:['flute','keys'],double:'reed',answers:'bell',echo:.29,
 bass:'b.....f...o.|b..t..o..f..',gtr:'p...........|......r.....',
 k:'k........K..|k..K........',s:'......r.....|......l...g.',h:'a..a..a..a..|a.xa..a..a.x',arp:'..12..3..2..|0..2..3.2.1.'
};
scores.festival={bpm:127,space:1.14,swing:.051,
 ch:'D D Bm7 A GM D Em7 A7 D F#m G A Bm G A7 A7',
 song:'F#A2d2.AB|AF#ED2.F#E|F#2B2d2BA|E2.A2.EF#|G2Bd2.BA|F#2AF#D2EF#|BG2EGABd|c#2A2.EAG|d2e.f#2ed|c#2AF#2.AB|d2Bg2.f#d|e2c#A2.GA|B2df#2edB|G2B2d2BG|A2EG2E2D|C#2E2A2.G',
 mix:[.372,.061,.054,.039],pick:'marimba',pluck:.19,vol:.253,voices:['reed','flute'],double:'steel',answers:'bell',
 bass:'b...f...o...f...|b..o..t.f...o.f.',gtr:'..q...q...q...q.|..r...q...q..q..',
 k:'k.....K.k.......|k..K....k...K...',s:'....c.......r..r|....r..g....c...',
 h:'a.x.a.x.a.x.a.x.|a.ax..a.a.x.a.x.',arp:'0.2..13...2.3..2|0..21.3.2..1..3.'
};
scores.home={bpm:77,beats:3,space:1.83,
 ch:'GM D6 Em7 Bm7 CM D Am7 Bm7 CM G Am7 Ds',
 song:'B2Ad2A|F#3.A2|G2Be2d|B3D2F#|G2ce2d|A3.D2|c2Be2d|d2AB2A|G2eg2e|d2BG2D|E2Ac2B|A2G2F#A',
 mix:[.138,0,.111,.072],pick:'keys',pluck:.118,vol:.237,voices:['string','flute'],double:'keys',answers:'bell',echo:.185,
 bass:'b.......f...|b...........',gtr:'',k:'k...........|............',s:'....r.......|............',h:'........a...|....a...a...',arp:'0...1.2.3...|..2.1...0...'
};
