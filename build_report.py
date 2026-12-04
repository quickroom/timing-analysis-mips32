from pathlib import Path
import csv, json
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION_START
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "submission"
OUT.mkdir(exist_ok=True)

def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd'); shd.set(qn('w:fill'), fill); tcPr.append(shd)

def borders(table, color='D9D9D9'):
    tbl = table._tbl; tblPr = tbl.tblPr
    b = tblPr.first_child_found_in('w:tblBorders')
    if b is None:
        b = OxmlElement('w:tblBorders'); tblPr.append(b)
    for edge in ('top','left','bottom','right','insideH','insideV'):
        e = b.find(qn('w:'+edge))
        if e is None: e = OxmlElement('w:'+edge); b.append(e)
        e.set(qn('w:val'), 'single'); e.set(qn('w:sz'), '4'); e.set(qn('w:color'), color)

def set_cell(cell, text, bold=False, color=None, size=9):
    cell.text = ''
    p = cell.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run(str(text)); r.bold = bold; r.font.size = Pt(size)
    if color: r.font.color.rgb = RGBColor.from_string(color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER

def add_table(doc, headers, rows, widths=None, font=8):
    table = doc.add_table(rows=1, cols=len(headers)); table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = 'Table Grid'; borders(table)
    for i,h in enumerate(headers):
        set_cell(table.rows[0].cells[i], h, True, 'FFFFFF', font); shade(table.rows[0].cells[i], '244C66')
    for ridx,row in enumerate(rows):
        cells = table.add_row().cells
        for i,v in enumerate(row):
            set_cell(cells[i], v, False, None, font)
            if ridx % 2 == 1: shade(cells[i], 'F3F6F8')
    if widths:
        for row in table.rows:
            for i,w in enumerate(widths): row.cells[i].width = Inches(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table

def add_heading(doc, text, level=1):
    p = doc.add_heading(text, level=level); p.style.font.color.rgb = RGBColor(0,0,0); return p

def make_plot():
    return None

def build():
    plot=make_plot()
    doc=Document(); sec=doc.sections[0]; sec.top_margin=Inches(.75); sec.bottom_margin=Inches(.7); sec.left_margin=Inches(.8); sec.right_margin=Inches(.8)
    styles=doc.styles; styles['Normal'].font.name='Aptos'; styles['Normal'].font.size=Pt(10.5)
    for s in ('Title','Heading 1','Heading 2','Heading 3'):
        styles[s].font.name='Aptos'; styles[s].font.color.rgb=RGBColor(0,0,0)
    # cover
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before=Pt(110)
    r=p.add_run('Timing Analysis on MIPS32'); r.bold=True; r.font.size=Pt(28); r.font.color.rgb=RGBColor(20,55,78)
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; r=p.add_run('Research Project Report'); r.font.size=Pt(17)
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before=Pt(38)
    p.add_run('Group members\n').bold=True; p.add_run('Alex Leal Rogers')
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before=Pt(55); p.add_run('Verified result: 1,048,576 of 1,048,576 t11 plaintext/ciphertext pairs matched').italic=True
    doc.add_page_break()
    add_heading(doc,'Executive summary',1)
    doc.add_paragraph('This report evaluates cache-based timing attacks against the supplied MIPS32 AES implementation. The timing field is the CPU-cycle latency around one rijndaelEncrypt call, with round keys already prepared. A simple first-round difference-of-means reference attack established a measurement baseline but could only rank cache-line groups. The successful method was an expanded final-round attack that combined 120 pairwise cache-line constraints with threshold weighting and min-sum belief propagation. It recovered the complete final-round key on both training datasets, recovered the blind final-round key, inverted the AES-128 key schedule to obtain K0, and reproduced every supplied blind ciphertext.')
    add_table(doc,['Dataset','Role','Traces','Timing range','Labels'],[['t00','Training','1,048,576','6,242–114,356 cycles','k and k0–k10 present'],['t01','Training','1,048,576','6,322–125,476 cycles','k and k0–k10 present'],['t11_blind','Assigned blind','1,048,576','6,273–146,323 cycles','key fields are zero placeholders']],[1.1,1.1,1.1,1.6,2.0])
    add_heading(doc,'1 Attack methodology',1)
    doc.add_paragraph('The implementation uses four-entry AES T-tables. A 32-byte cache line holds eight adjacent four-byte entries, so a lookup can leak the cache-line group of its index when cache state and contention make the memory access cost variable. The first encryption round exposes indices pt[i] XOR K0[i] for individual master-key bytes. The final round is more useful: it uses the S-box table Te4 without MixColumns, and a candidate last-round byte q predicts the lookup index S⁻¹(ct[i] XOR q).')
    add_heading(doc,'2 Timing leakage and data preprocessing',1)
    doc.add_paragraph('The loader reads each archive directly and exposes pt, ct, and t. Plaintext and ciphertext are 16-byte hexadecimal strings. Timing values are integer CPU cycles, not seconds. For the final attack we retained traces with t ≤ 2 × the minimum timing in the dataset, following the project paper\'s outlier rule. Each ciphertext-byte pair was grouped by the predicted cache-line collision condition and assigned its conditional mean timing. The threshold-weight transform retained only the lowest 16 candidates in each 256 × 256 pair table, assigning larger weight to lower means.')
    add_heading(doc,'3 Preliminary methods and their limits',1)
    doc.add_paragraph('The reference first-round difference-of-means attack scores each of 256 guesses for each byte by comparing mean timing for predicted cache-line groups. Eight guesses tie because a 32-byte line contains eight four-byte table entries. We also evaluated timing DPA/CTA models, cross-key templates, a small NumPy MLP, independent final-round byte scoring, and sparse/local variants of the expanded attack. These methods improved some individual ranks, but only the complete 120-pair min-sum configuration recovered all 16 bytes of a round key on both training files. The other methods are therefore supporting evidence about leakage and limitations, not competing successful full-key attacks.')
    add_table(doc,['Method','Target','Joint full-key recovery','Outcome'],[
        ['Difference of means','K0 cache-line groups','No','Reference byte rankings; eight-way ties'],
        ['Profile/template and histogram variants','K0 byte rankings','No','Template mean rank 96; no complete key'],
        ['DPA/CTA and NumPy MLP','K0/K10 byte rankings','No','Best DPA means 91.6/92.5; MLP 97.0/157.5; no complete key'],
        ['Sparse/local expanded variants','K10','No','16-pair graph and coordinate descent fail'],
        ['Expanded final round','K10','Yes','Exact K10 on t00 and t01; blind K10 recovered']], [1.7,1.5,1.5,2.2],8)
    add_heading(doc,'4 Attack comparison',1)
    rows=[]
    for name in ('t00','t01'):
        with (ROOT/'validation'/f'{name}_ranks.csv').open() as f:
            ranks=[int(r['rank_256']) for r in csv.DictReader(f) if int(r['traces'])==1048576]
        summary=json.loads((ROOT/'breakthroughs'/f'{name}_expanded_final_round.json').read_text())
        rows.append([name,f'{sum(ranks)/16:.1f}','No','Yes' if summary['local_candidate_matches_k10'] else 'No'])
    add_table(doc,['Training set','Reference mean rank','Reference full key','Expanded K10 recovery'],rows,[1.4,1.5,1.5,1.8],8)
    doc.add_paragraph('The reference attack is included because it demonstrates the first-round leakage and its cache-line ambiguity. It does not recover a complete key. The expanded final-round method changes the recovery problem: it uses all 120 byte-pair factors simultaneously, solves for all 16 K10 bytes, and succeeds on both labeled training datasets. Lower byte-ranking score is useful for diagnosing leakage, but full-key recovery is the decisive criterion.')
    add_heading(doc,'5 Expanded final-round attack',1)
    doc.add_paragraph('For every pair i,j, the attack tests all 65,536 candidate (q_i,q_j) pairs. It selects traces satisfying line(S⁻¹(C_i XOR q_i)) = line(S⁻¹(C_j XOR q_j)). The complete 120-edge graph supplies constraints between all 16 final-round bytes. Min-sum belief propagation estimates a globally consistent 16-byte k10. AES-128 key expansion is bijective, so reversing the recurrence from k10 reconstructs k9 through k0 and the master key.')
    add_heading(doc,'6 Experimental results',1)
    doc.add_paragraph('On t00 and t01, the threshold-weighted expanded-final-round method recovered the labeled k10 exactly in both cases. This selected the stronger method before applying it to the blind archive. On t11_blind it recovered k10 = 30bfd5db843251e52c3d452e7522a7c2. Reversing the schedule produced master key ff418fff04b26dda29b32b5849a6f1b9. Encrypting all 1,048,576 supplied plaintexts with that key reproduced all 1,048,576 supplied ciphertexts.')
    add_table(doc,['Check','Result'],[['t00 expanded attack','Exact labeled k10'],['t01 expanded attack','Exact labeled k10'],['t11 k10 candidate','30bfd5db843251e52c3d452e7522a7c2'],['t11 master key','ff418fff04b26dda29b32b5849a6f1b9'],['Blind AES verification','1,048,576 / 1,048,576']],[2.0,4.5],9)
    add_heading(doc,'7 Challenges and limitations',1)
    doc.add_paragraph('The reference first-round attack is intrinsically ambiguous at low three bits because eight table entries share a cache line. Timing is also noisy, cache alignment is not specified by the trace files, and the data do not document a cache flush before each encryption. Several methods gave plausible ranks without recovering a full key. The successful attack depends on the richer pairwise final-round model, trace filtering, and global optimization. The blind result is nevertheless strongly verified because it matches every independent plaintext/ciphertext pair.')
    add_heading(doc,'8 Reproducibility and artifacts',1)
    doc.add_paragraph('The root contains the loader, reference attack, validation, and final attack. The experiments folder contains the DPA/CTA, template, NumPy MLP, single-byte, and expanded-method comparisons; METHOD_AUDIT.md records the cache and Te0–Te4 assumptions. A CNN/autoencoder was not claimed because the archives provide only one fixed key each and the environment has no deep-learning framework, so it would not establish cross-key generalization.')
    # appendix full rankings
    appendix_heading = add_heading(doc,'Appendix A Complete K0 candidate rankings for t11',1)
    appendix_heading.paragraph_format.page_break_before = True
    doc.add_paragraph('The following rankings are for the original AES-128 master-key bytes K0, not k10. They are ordered from highest to lowest score from blind_ranked_guesses.csv. Ties are retained. Each line contains all 256 candidates for one byte.')
    rankings={i:[] for i in range(16)}
    with (ROOT/'blind_ranked_guesses.csv').open() as f:
        for row in csv.DictReader(f): rankings[int(row['byte_position'])].append(row['guess_hex'])
    for i in range(16):
        p=doc.add_paragraph(); p.paragraph_format.space_after=Pt(2); r=p.add_run(f'K0 byte {i:02d}: '); r.bold=True
        r=p.add_run(' '.join(rankings[i])); r.font.name='Courier New'; r.font.size=Pt(6.5)
    doc.add_paragraph('Source: blind_ranked_guesses.csv. These are complete K0 rankings from the separable first-round profile reference attack and are included as the required 16 × 256 ranking artifact. The verified key itself was recovered with the joint expanded-final-round attack, which targets K10 before schedule inversion.')
    path=OUT/'Timing_Analysis_on_MIPS32_Report.docx'; doc.save(path); print(path)

if __name__=='__main__': build()
