import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def ids(**kwargs):
 return [f'{k}-{n}' for k,v in kwargs.items() for n in v]
def R(a,b):return list(range(a,b+1))
chapters={}
def chapter(key,book,num,title,pages,concepts,direct,related=None):
 chapters[key]=dict(book=book,num=num,title=title,pages=pages,concepts=concepts,direct=direct,related=[i for i in (related or []) if i not in direct])
chapter('P2','PLLT',2,'First Language Acquisition','21–49','behaviorism · nativism · functional approaches · input · practice · discourse',ids(),ids(sla=[1,4,9,24,29]))
chapter('P4','PLLT',4,'Human Learning','78–108','behavioral/cognitive learning · Vygotsky · transfer · interference · overgeneralization',ids(sla=[14,17,22,25,28,29]),ids(sla=[24,26],methods=[49]))
chapter('P5','PLLT',5,'Individual Differences','109–139','learning styles · autonomy · self-regulation · cognitive/social/compensatory strategies',ids(sla=[6,12,15,31],methods=[7,25]),ids(assessment=[31],methods=[17,30]))
chapter('P8','PLLT',8,'Communicative Competence','205–240','communicative competence · speech acts · pragmatics · discourse · CLT/TBLT',ids(sla=[5,10,15,19,23],methods=[19,27],curriculum=[17,18,23,24]),ids(sla=[11,18,21],sem=[5,7,9,16,17,20]))
chapter('P9','PLLT',9,'Interlanguage','242–278','learner language · developmental stages · error analysis · transfer · focus on form · corrective feedback',ids(sla=[1,2,3,4,7,9,13,14,16,20,22,27,28,29,30],methods=[4,36,49],syntax=[53]),ids(sla=[5,15,21]))
chapter('P10','PLLT',10,'Sorting through Perspectives on SLA','279–305','input hypothesis · UG · emergentism · noticing · ZPD · interaction · skill acquisition',ids(sla=[3,4,8,11,16,17,18,21,24,25,26,27,29,30],methods=[47],syntax=[53]),ids(sla=[1,7,9,13,20,23]))
chapter('T2','TBP',2,'A Century of Language Teaching','14–38','GTM · Direct Method · ALM · designer methods · notional-functional syllabus · CLT',ids(curriculum=[17,18,23]),ids(sla=[24,28,29],curriculum=[20,24],methods=[23,46]))
chapter('T3','TBP',3,'Contextualizing Communicative Approaches','39–65','learner-centered · TBLT · project-based · SBI · CBI · immersion · corpus-based teaching',ids(curriculum=[10,24],methods=[10,25,31,41],sla=[6,31]),ids(curriculum=[2,17,20],methods=[14,33,47]))
chapter('T4','TBP',4,'Teaching by Principles','66–87','automaticity · transfer · reward · self-regulation · identity · interaction · agency',ids(sla=[11,14,17,18,21,25,28,30],methods=[17,25,47]),ids(sla=[6,12,26],methods=[1,2,39],assessment=[31]))
chapter('T6','TBP',6,'Teaching Across Age Levels','108–129','children/adolescents/adults · cognitive development · attention · affect · meaningful language',ids(),ids(sla=[12,26],methods=[1,39],curriculum=[8,16]))
chapter('T7','TBP',7,'Teaching Across Proficiency Levels','130–154','proficiency scales · beginner/intermediate/advanced · level-appropriate tasks',ids(curriculum=[16]),ids(curriculum=[4,7,13,17],methods=[6,8,11],assessment=[18,26]))
chapter('T20','TBP',20,'Language Assessment: Principles and Issues','488–511','practicality · reliability · validity · authenticity · washback · test types · alternatives',ids(assessment=[2,4,5,6,7,8,10,11,13,17,18,19,20,21,23,26,27,28,30]),ids(assessment=[1,3,9,12,14,15,16,22,24,25,29,31]))
chapter('A1','ACP',1,'Articulation and Acoustics','2–26','speech production · place/manner · consonant/vowel articulation · suprasegmentals',ids(phon=[4,7,9,11,12,13,16,17,19,20,21,23,24,28,30,31,32,33,35,38,39,41,42]),ids(phon=[1,3,6]))
chapter('A2','ACP',2,'Phonology and Phonetic Transcription','35–51','IPA · phoneme/allophone · contrastive/complementary distribution · phonology',ids(phon=[3,11,21,30,31,33,36,37,40,41]),ids(phon=[2,4,12,17,18,19,23,38,42]))
chapter('A3','ACP',3,'The Consonants of English','60–81','stops · aspiration · fricatives · nasals · approximants · overlapping gestures · allophones · diacritics',ids(phon=[2,4,7,11,12,13,16,17,19,21,23,30,31,32,33,38,42]),ids(phon=[3,9,36,37]))
chapter('A4','ACP',4,'English Vowels','89–110','vowel quality · diphthongs · rhotic vowels · unstressed syllables · tense/lax · allophones',ids(phon=[1,15,20,24,25,26,27]),ids(phon=[2,14,28,32]))
chapter('A5','ACP',5,'English Words and Sentences','115–138','connected speech · stress · sentence rhythm · intonation',ids(phon=[2,5,6,10,12,14,19,22,27,29,30,38,39,43]),ids(phon=[1,13,25,26,33,35]))
chapter('C2','CLA',2,'Phonetics: the sounds of language','14–52','transcription · sound classes · articulation · vowels · suprasegmentals',ids(phon=[1,4,7,11,12,13,15,16,17,19,20,21,23,24,30,31,32,33,38,39,41,42]),ids(phon=[3,9,25,35,36,37]))
chapter('C3','CLA',3,'Phonology: contrasts and patterns','57–88','segments · syllables · features · derivations and rules',ids(phon=R(1,38)+R(40,43)),ids(phon=[39],syntax=[5,8]))
chapter('C4','CLA',4,'Morphology: the analysis of word structure','100–128','morphemes · derivation · compounding · inflection · morphophonemics',ids(syntax=[3,5,8,16,36,45],phon=[8,10,18,26,29,34,42,43]),ids(phon=[1,25],sla=[22]))
chapter('C5','CLA',5,'Syntax: the analysis of sentence structure','139–174','categories · structure · complement options · Move · UG · additional structures',ids(syntax=[x for x in R(1,53) if x not in [3,5,8,16,36,45]]),ids(sem=[4,8,11,14,15],sla=[1,9]))
chapter('C6','CLA',6,'Semantics: the study of meaning','183–210','logic · lexical meaning · VP meaning · context · structural interpretation',ids(sem=R(1,21),syntax=[12,46]),ids(syntax=[7,20,30,41],sla=[10,19]))
# 일정별 세부 범위: 직접 관련 목록에 우선 적용, 나머지는 챕터 전체에서 검토 가능.
schedule=[]
def day(date,key,label=None,scope=None,focus=None):
 schedule.append(dict(date='2027-'+date,chapter=key,label=label or f'Ch {chapters[key]["num"]}',scope=scope or chapters[key]['pages'],focus=focus))
day('01-04','P2');day('01-05','A1','Ch 1 · 전반','2–15',ids(phon=[4,7,9,11,13,19,23,28,31,32,38,41,42]))
day('01-06','P4');day('01-07','A1','Ch 1 · 후반','15–26',ids(phon=[1,12,16,17,20,21,24,30,33,35,39]))
day('01-11','P5');day('01-12','A2','Ch 2 · 전반','35–45',ids(phon=[11,21,30,31,33]))
day('01-13','P8');day('01-14','A2','Ch 2 · 후반','45–51',ids(phon=[3,11,21,36,37,40,41]))
day('01-18','P9');day('01-19','A3','Ch 3 · 전반','60–76',ids(phon=[4,7,11,12,13,16,17,19,23,30,31,32,33,38,42]))
day('01-20','P10');day('01-21','A3','Ch 3 · 후반','76–81',ids(phon=[2,12,19,21,30,31,33]))
day('01-25','T2');day('01-26','A4','Ch 4 · 전반','89–99',ids(phon=[1,15,20,24]))
day('01-27','T3');day('01-28','A4','Ch 4 · 후반','99–110',ids(phon=[1,20,25,26,27]))
day('02-01','T4');day('02-02','A5','Ch 5 · 전반','115–126',ids(phon=[2,5,6,10,12,14,19,22,27,29,30,38,43]))
day('02-03','T6');day('02-04','A5','Ch 5 · 후반','126–138',ids(phon=[39]))
day('02-08','T7');day('02-10','T20')
day('02-15','C2','Phonetics','14–52')
day('02-16','C3','Phonology','57–88')
day('02-17','C5','Syntax 1','5.1–5.2 (추정)',ids(syntax=[1,2,7,10,11,12,13,17,20,22,24,26,27,30,31,32,33,34,35,37,38,39,40,42,43,46,47,48,51,52,53]))
day('02-18','C5','Syntax 2','5.3–5.5 (추정)',ids(syntax=[4,6,9,14,15,18,19,20,21,23,25,26,28,29,32,38,39,41,44,49,50,53]))
day('02-22','C6','Semantics 1','6.1–6.3 (추정)',ids(sem=[1,3,6,10,13,15,18,19,21],syntax=[12]))
day('02-23','C6','Semantics 2','6.4–6.5 (추정)',ids(sem=[2,4,5,7,8,9,11,12,14,16,17,20],syntax=[46]))
day('02-24','C4','Morphology','100–128')
meetings=[dict(date='2027-'+d,label=l,chapters=c) for d,l,c in [
('01-08','Zoom 문제풀이',['A1','P2','P4']),('01-15','Zoom 문제풀이',['A2','P5','P8']),('01-22','Zoom 문제풀이',['A3','P9','P10']),('01-29','Zoom 문제풀이',['A4','T2','T3']),('02-05','Zoom 문제풀이',['A5','T4','T6']),('02-09','음성학 발표 준비',['A1','A2','A3','A4','A5']),('02-11','음성학 발표 준비',['A1','A2','A3','A4','A5']),('02-12','Zoom · 음성학 발표',['T7','T20','A1','A2','A3','A4','A5']),('02-19','Zoom 문제풀이',['C2','C3','C5']),('02-25','Morphology 발표 준비',['C4']),('02-26','Zoom · Morphology 발표',['C6','C4'])]]
(ROOT/'data/plan.json').write_text(json.dumps(dict(chapters=chapters,schedule=schedule,meetings=meetings),ensure_ascii=False,indent=2),encoding='utf-8')
