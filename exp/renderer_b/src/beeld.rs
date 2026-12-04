//! Tekst naar blad: elk teken krijgt een cel die precies op het 28x28-patchraster van Claude past.
//! Een blad van 39x39 patches (1092x1092 px) kost 1521 tokens, op elk Claude-model onder de grens van 1568.
use ab_glyph::{Font, FontVec, PxScale, ScaleFont, point};

pub const PATCH: usize = 28;
pub const BLAD: usize = 39;

/// Hoe een blad getekend wordt. `kol` x `rij` is het aantal tekens per patch.
#[derive(Clone, Debug)]
pub struct Vorm {
    pub kol: usize,
    pub rij: usize,
    /// verschuiving in pixels, om te meten wat uitlijning op het patchraster doet
    pub schuif: (f32, f32),
    /// regels achter elkaar, met een teken voor het regeleinde
    pub doorlopend: bool,
    /// elke regel een eigen inktkleur, zodat regels in doorlopende tekst uit elkaar blijven
    pub kleur: bool,
    /// om en om een licht getinte achtergrond per regel
    pub zebra: bool,
    pub font: String,
    /// hoogte van stok plus staart als deel van de celhoogte
    pub vul: f32,
    pub patches: (usize, usize),
}

impl Default for Vorm {
    fn default() -> Self {
        Vorm {
            kol: 6,
            rij: 2,
            schuif: (0.0, 0.0),
            doorlopend: true,
            kleur: false,
            zebra: false,
            font: "/System/Library/Fonts/Menlo.ttc".into(),
            vul: 1.0,
            patches: (BLAD, BLAD),
        }
    }
}

impl Vorm {
    pub fn kolommen(&self) -> usize {
        self.patches.0 * self.kol
    }
    pub fn rijen(&self) -> usize {
        self.patches.1 * self.rij
    }
    pub fn tekens_per_blad(&self) -> usize {
        self.kolommen() * self.rijen()
    }
    /// Leest een vorm als `6x3,door,kleur,zebra,schuif=2.5:3,vul=0.9,font=/pad,blad=39x39`.
    pub fn lees(s: &str) -> Result<Vorm, String> {
        let mut v = Vorm { doorlopend: false, ..Vorm::default() };
        for d in s.split(',') {
            let fout = || format!("onbekend deel van de vorm: {d}");
            match d.split_once('=') {
                None => match d {
                    "door" => v.doorlopend = true,
                    "kleur" => v.kleur = true,
                    "zebra" => v.zebra = true,
                    "regels" => v.doorlopend = false,
                    _ => {
                        let (a, b) = d.split_once('x').ok_or_else(fout)?;
                        v.kol = a.parse().map_err(|_| fout())?;
                        v.rij = b.parse().map_err(|_| fout())?;
                    }
                },
                Some(("schuif", w)) => {
                    let (a, b) = w.split_once(':').ok_or_else(fout)?;
                    v.schuif = (a.parse().map_err(|_| fout())?, b.parse().map_err(|_| fout())?);
                }
                Some(("vul", w)) => v.vul = w.parse().map_err(|_| fout())?,
                Some(("font", w)) => v.font = w.into(),
                Some(("blad", w)) => {
                    let (a, b) = w.split_once('x').ok_or_else(fout)?;
                    v.patches = (a.parse().map_err(|_| fout())?, b.parse().map_err(|_| fout())?);
                }
                _ => return Err(fout()),
            }
        }
        Ok(v)
    }
}

pub struct Blad {
    pub png: Vec<u8>,
    pub breed: usize,
    pub hoog: usize,
    pub tekens: usize,
}

impl Blad {
    /// Officiele telling: ceil(breed/28) * ceil(hoog/28).
    pub fn tokens(&self) -> usize {
        self.breed.div_ceil(PATCH) * self.hoog.div_ceil(PATCH)
    }
}

/// Zoveel cellen mag een rij aan het eind leeg blijven om een woord heel te houden.
const BREEK: usize = 40;

const INKT: [[u8; 3]; 4] = [[0, 0, 0], [150, 0, 20], [0, 40, 170], [0, 95, 30]];

struct Cel {
    c: char,
    regel: usize,
}

/// Legt de tekst in cellen: per rij een lijst cellen, met voor elke cel het regelnummer van de bron.
fn leg(tekst: &str, v: &Vorm) -> Vec<Vec<Cel>> {
    let kol = v.kolommen();
    let mut rijen: Vec<Vec<Cel>> = Vec::new();
    if v.doorlopend {
        let regels: Vec<&str> = tekst.split('\n').collect();
        let mut alles: Vec<Cel> = Vec::with_capacity(tekst.len());
        for (i, l) in regels.iter().enumerate() {
            alles.extend(l.chars().map(|c| Cel { c, regel: i }));
            if i + 1 < regels.len() {
                alles.push(Cel { c: '⏎', regel: i });
            }
        }
        // Breek na een spatie of regeleinde: een hash of pad dat over de rijgrens valt wordt vaker verkeerd gelezen
        // (2 van 16 tegen 0 van 464 die heel op een rij staan). Een te lang woord breekt gewoon.
        let mut rest = alles.into_iter().peekable();
        let mut rij: Vec<Cel> = Vec::with_capacity(kol);
        while rest.peek().is_some() {
            while rij.len() < kol {
                let Some(c) = rest.next() else { break };
                rij.push(c);
            }
            let vol = rest.peek().is_some();
            let knip = match rij.iter().rposition(|c| c.c == ' ' || c.c == '⏎') {
                Some(p) if vol && p + 1 + BREEK >= kol => p + 1,
                _ => rij.len(),
            };
            let over = rij.split_off(knip);
            rijen.push(std::mem::replace(&mut rij, over));
        }
        if !rij.is_empty() {
            rijen.push(rij);
        }
    } else {
        for (i, l) in tekst.split('\n').enumerate() {
            let cs: Vec<char> = l.chars().collect();
            if cs.is_empty() {
                rijen.push(Vec::new());
            }
            for stuk in cs.chunks(kol) {
                rijen.push(stuk.iter().map(|&c| Cel { c, regel: i }).collect());
            }
        }
    }
    rijen
}

pub fn font(pad: &str) -> Result<FontVec, String> {
    let b = std::fs::read(pad).map_err(|e| format!("{pad}: {e}"))?;
    FontVec::try_from_vec_and_index(b, 0).map_err(|e| format!("{pad}: {e}"))
}

/// Voor tekens die het gewone lettertype niet heeft (braille, symbolen, Chinees): anders staat er een leeg blokje.
const RESERVE: [&str; 3] = ["/System/Library/Fonts/Apple Symbols.ttf", "/Library/Fonts/Arial Unicode.ttf", "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"];

/// Tekent de tekst op zo min mogelijk bladen. Het laatste blad is in hoogte afgekapt op hele patches.
pub fn teken(tekst: &str, v: &Vorm) -> Result<Vec<Blad>, String> {
    let f = font(&v.font)?;
    let cw = PATCH as f32 / v.kol as f32;
    let ch = PATCH as f32 / v.rij as f32;
    // hoogte en breedte los: de letter vult de cel, ook als die smal is (hoogte telt voor het lezen, breedte nauwelijks)
    let smal = f.as_scaled(PxScale::from(100.0)).h_advance(f.glyph_id('M')) / 100.0;
    let schaal = PxScale { x: cw * 0.98 / smal, y: ch * v.vul };
    let reserve: Vec<FontVec> = if tekst.is_ascii() { Vec::new() } else { RESERVE.iter().filter_map(|p| font(p).ok()).collect() };

    let rijen = leg(tekst, v);
    let mut uit = Vec::new();
    for blok in rijen.chunks(v.rijen().max(1)) {
        let langst = blok.iter().map(|r| r.len()).max().unwrap_or(1).max(1);
        let pb = langst.div_ceil(v.kol).min(v.patches.0).max(1);
        let ph = blok.len().div_ceil(v.rij).max(1);
        let (breed, hoog) = (pb * PATCH, ph * PATCH);
        let mut px = vec![255u8; breed * hoog * 3];
        let mut tekens = 0;
        for (ri, rij) in blok.iter().enumerate() {
            for (ci, cel) in rij.iter().enumerate() {
                tekens += 1;
                let x0 = ci as f32 * cw + v.schuif.0;
                let y0 = ri as f32 * ch + v.schuif.1;
                if v.zebra && cel.regel % 2 == 1 {
                    let (xa, xb) = (x0.round() as usize, ((x0 + cw).round() as usize).min(breed));
                    let (ya, yb) = (y0.round() as usize, ((y0 + ch).round() as usize).min(hoog));
                    for y in ya..yb {
                        for x in xa..xb {
                            let i = (y * breed + x) * 3;
                            px[i..i + 3].copy_from_slice(&[226, 238, 255]);
                        }
                    }
                }
            }
            for (ci, cel) in rij.iter().enumerate() {
                if cel.c == ' ' {
                    continue;
                }
                let c = if cel.c == '\t' { '→' } else { cel.c };
                let inkt = if v.kleur { INKT[cel.regel % INKT.len()] } else { INKT[0] };
                let x0 = ci as f32 * cw + v.schuif.0;
                let y0 = ri as f32 * ch + v.schuif.1;
                let anders = (f.glyph_id(c).0 == 0).then(|| reserve.iter().find(|r| r.glyph_id(c).0 != 0)).flatten();
                let lf = anders.unwrap_or(&f);
                let id = lf.glyph_id(c);
                // een teken uit de reserve krijgt zijn eigen breedte precies in de cel
                let sch = match anders {
                    Some(r) => {
                        let b = r.as_scaled(PxScale::from(100.0)).h_advance(id) / 100.0;
                        PxScale { x: (cw * 0.98 / b.max(0.05)).min(ch), y: ch * v.vul }
                    }
                    None => schaal,
                };
                let s = lf.as_scaled(sch);
                let basis = (ch - (s.ascent() - s.descent())) / 2.0 + s.ascent();
                let vrij = (cw - s.h_advance(id)) / 2.0;
                let g = id.with_scale_and_position(sch, point(x0 + vrij.max(0.0), y0 + basis));
                if let Some(o) = lf.outline_glyph(g) {
                    let bb = o.px_bounds();
                    o.draw(|gx, gy, dek| {
                        let x = bb.min.x as i32 + gx as i32;
                        let y = bb.min.y as i32 + gy as i32;
                        if x < 0 || y < 0 || x as usize >= breed || y as usize >= hoog {
                            return;
                        }
                        let i = (y as usize * breed + x as usize) * 3;
                        // iets zwaarder dan lineair: kleine letters blijven zo donker genoeg
                        let d = (dek.min(1.0) * 1.25).min(1.0);
                        for k in 0..3 {
                            let oud = px[i + k] as f32;
                            px[i + k] = (oud + (inkt[k] as f32 - oud) * d).round() as u8;
                        }
                    });
                }
            }
        }
        uit.push(Blad { png: png(&px, breed, hoog, v.kleur || v.zebra)?, breed, hoog, tekens });
    }
    Ok(uit)
}

fn png(px: &[u8], breed: usize, hoog: usize, kleur: bool) -> Result<Vec<u8>, String> {
    let mut b = Vec::new();
    {
        let mut e = png::Encoder::new(&mut b, breed as u32, hoog as u32);
        e.set_depth(png::BitDepth::Eight);
        e.set_compression(png::Compression::High);
        let data: Vec<u8> = if kleur {
            e.set_color(png::ColorType::Rgb);
            px.to_vec()
        } else {
            e.set_color(png::ColorType::Grayscale);
            px.iter().step_by(3).copied().collect()
        };
        let mut w = e.write_header().map_err(|e| e.to_string())?;
        w.write_image_data(&data).map_err(|e| e.to_string())?;
    }
    Ok(b)
}

#[cfg(test)]
mod proef {
    use super::*;

    #[test]
    fn blad_kost_wat_de_docs_zeggen() {
        let v = Vorm::lees("6x2,door").unwrap();
        assert_eq!(v.tekens_per_blad(), 18_252);
        let b = teken(&"abc ".repeat(6000), &v).unwrap();
        assert_eq!(b.len(), 2);
        assert_eq!((b[0].breed, b[0].hoog, b[0].tokens()), (1092, 1092, 1521));
        // het laatste blad is niet hoger dan nodig
        assert!(b[1].hoog < 1092 && b[1].hoog % PATCH == 0);
        assert_eq!(b.iter().map(|b| b.tekens).sum::<usize>(), 24_000);
    }

    #[test]
    fn geen_woord_over_de_rijgrens() {
        let v = Vorm::lees("6x2,door").unwrap();
        let t: String = (0..400).map(|i| format!("stap {i} commit {:012x}\n", 0xa1b2c3d4e5f6u64 + i * 7_777_777)).collect();
        let rijen = leg(t.trim_end(), &v);
        let plat: String = rijen.iter().flatten().map(|c| c.c).collect();
        assert_eq!(plat.replace('⏎', "\n"), t.trim_end());
        for r in &rijen[..rijen.len() - 1] {
            assert!(r.len() <= v.kolommen() && matches!(r.last().unwrap().c, ' ' | '⏎'));
        }
        // een woord dat langer is dan een rij breekt, en er gaat niets verloren
        let lang = "x".repeat(1000);
        assert_eq!(leg(&lang, &v).iter().map(|r| r.len()).sum::<usize>(), 1000);
    }

    #[test]
    fn braille_en_symbolen_zijn_geen_blokjes() {
        let v = Vorm::lees("6x2,door").unwrap();
        let een = |t: &str| teken(t, &v).unwrap().remove(0).png;
        // Menlo heeft geen braille: zonder reserve waren dit twee gelijke blokjes
        assert_ne!(een("\u{2847}"), een("\u{2838}"));
        assert_ne!(een("\u{2847}"), een("\u{4e2d}"));
    }

    #[test]
    fn klein_stuk_kost_weinig() {
        let b = teken(&"x".repeat(600), &Vorm::lees("6x2,door").unwrap()).unwrap();
        assert!(b[0].tokens() <= 78, "{}", b[0].tokens());
    }
}
