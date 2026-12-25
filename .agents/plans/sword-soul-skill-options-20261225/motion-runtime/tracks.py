"""Time in active ms; root relocates only at the stated cels. Height is positive up."""
TRACKS = {
    'ghost_slash': '0:set 48:coil 110:wait 210:turn 238:g795 272:edge 330:carry 370:back 430:pull 490:brace 541:rest',
    'uppercut': '0:rest 45:brace 79:dip 120:low 164:up 211:high 260:up 305:set 368:rest',
    'block': '0:set 30:seal 60:block 192:resist 253:block 400:seal 450:focus 490:rest',
    'thrust': '0:set 48:point 90:set 136:jab 180:point 228:set 254:thrust 300:jab 338:point 390:rest',
    'silver_airdrop': '0:float:0:77 36:tuck:0:85 60:fall:0:86 114:fall:0:77 160:fall:0:61 210:fall:0:43 248:fall:0:21 290:plant 335:land 400:brace 452:rest',
    'air_combo': '0:tuck:0:57 60:float:0:68 105:cut:0:73 135:over:0:71 160:cut:0:65 222:slash:0:50 260:float:0:32 280:tuck:0:18 310:land 355:brace 391:rest',
    'kazan_field': '0:set 65:seal 124:mark 160:mark 208:plant 280:mark 340:set 405:rest',
    'wave_grab': '0:brace 50:reach 110:turn 154:jab 200:up 260:high 320:seal 370:edge 412:low 460:back 529:brace 580:rest',
    'crash_strike': '0:brace 34:spring 62:tuck:8:25 97:tuck:17:46 135:over:27:62 170:over:33:65 208:cut:39:52 252:slash:43:26 290:fall:44:7 303:land:44 400:dip:44 481:brace:44 551:rest:44',
    'triple_slash': '0:coil 31:run:10 65:turn:23 104:edge:38 154:back:38 180:rush:38 200:low:45 241:set:58 273:up:72 315:high:72 340:seal:72 372:run:80 412:turn:96 455:carry:112 510:back:112 550:pull:112 596:brace:112 669:rest:112',
    'ground_wave': '0:set 50:seal 117:up 150:edge 178:low 230:land 283:dip 339:brace 381:rest',
    'backstep_slash': '0:brace 12:spring 49:tuck:-10:19 89:lean:-22:31 120:float:-30:37 166:cut:-30:33 207:lean:-30:21 230:tuck:-30:10 257:brace:-30 318:rest:-30',
    'cross_cut': '0:set 50:coil 100:turn 157:edge 186:carry 210:high 240:up 273:low 325:land 350:dip 430:brace 488:rest',
    'moon_slash': '0:coil 41:wait 80:turn 128:edge 160:back 200:dip 248:low 282:up 331:high 360:seal 414:set 493:rest',
    'soul_grip': '0:rest 48:reach 100:reach 143:grip 210:reach 292:burst 333:grip 380:reach 475:brace 523:rest',
    'li_gui': '0:set 40:coil 90:wait 142:turn 178:edge 200:back 224:low 260:up 300:high 320:seal 362:set 398:carry 435:low 450:pull 490:brace 548:set 587:rest',
    'flow_stance': '0:set 39:brace 90:coil 157:wait 270:coil 310:brace 354:set 382:rest',
    'flow_stab': '0:coil 45:wait 100:point 129:jab:25 165:thrust:53 230:jab:53 276:set:53 317:brace:53 358:rest:53',
    'flow_leap': '0:coil 55:spring 100:tuck:0:6 140:tuck:16:36 182:float:37:57 213:float:53:64 244:cut:67:68 280:over:74:64 312:cut:80:54 354:slash:86:37 410:tuck:89:15 450:land:90 501:brace:90 565:rest:90',
    'breaker_rising': '0:rush 35:run:22 70:rush:50 120:dip:72 158:low:72 200:up:72 242:high:72 280:seal:72 350:edge:72 389:land:72 430:dip:72 501:brace:72 573:rest:72',
    'flow_rise': '0:coil 58:wait 106:spring 150:dip 190:low:7 230:up:14:18 268:rise:21:54 310:over:25:72 351:rise:27:64 397:float:28:40 438:tuck:28:18 470:brace:28 548:set:28 590:rest:28',
    'dragon_dash': '0:set 50:coil 98:wait 140:rush 174:run:20 216:rush:47 260:edge:78 290:back:78 321:run:99 360:turn:128 410:carry:156 440:back:156 505:pull:156 560:brace:156 622:set:156 697:rest:156',
    'dragon_breaker': '0:set 58:brace 133:coil 180:rush 206:run:24 240:thrust:54 271:rush:84 300:dip:84 338:low:84 372:up:84 423:rise:84:29 480:over:84:46 537:cut:84:39 587:slash:84:24 621:fall:84:11 642:land:84 695:dip:84 765:brace:84 819:rest:84',
    'phantom_sword_dance': '0:rest 53:set 115:coil 180:turn 240:edge 280:back 316:low 360:up 403:high 446:seal 480:low 521:back 557:turn 600:carry 643:up 680:set 720:jab 753:point 780:wait 826:turn 880:g829 919:g895 967:g980 1000:g1040 1085:g1140 1165:set 1230:rest',
    'meteor_fall': '0:brace 38:spring 77:tuck:0:21 117:float:0:48 160:rise:0:69 201:over:0:74 240:cut:0:76 300:float:0:77 352:over:0:77 400:slash:0:75 460:tuck:0:76 512:over:0:76 560:cut:0:75 610:float:0:74 640:fall:0:70 692:fall:0:61 740:fall:0:44 792:fall:0:19 830:plant 840:land 910:brace 983:rest',
    'extreme_break_slash': '0:set 80:focus 177:seal 280:block 354:resist 400:turn 454:carry 501:back 580:pull 672:brace 737:set 787:rest',
    'instant_slash': '0:set 42:coil 80:wait 110:rush 131:run:36 160:edge:82 185:back:112 210:pull:112 258:brace:112 310:set:112 396:focus:112 445:rest:112',
    'formless_cut': '0:set 80:focus 150:seal 182:up 210:low 251:back 296:turn 330:carry 376:up 410:high 450:seal 511:focus 553:turn 594:edge 638:carry 690:back 783:brace 843:set 891:rest',
}


def parse_tracks(grand):
    tracks={}
    for key,score in TRACKS.items():
        rows=[]
        for line in score.split():
            t,pose,x,y,*_=line.split(':')+['0','0']
            rows.append((int(t),pose,int(x),int(y)))
        tracks['ss_'+key]=rows
    tracks['ss_air_break_draw']=grand
    # Isolated short rhythm. Borrow shared grip and sweep shapes, never choose or retime A/B.
    tracks['ss_draw_slash']=[(t,'g'+str(p),0,0) for t,p in [(0,0),(30,100),(60,180),(90,240),(110,330)]]
    tracks['ss_draw_slash'] += [(t-580,p,x,y) for t,p,x,y in grand if 700<=t<=1140]
    tracks['ss_draw_slash'].append((579,'g1200',0,0))
    return tracks
