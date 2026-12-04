//! Renderer B of the paper: `renderer_b beeld <cols>x2 <outprefix>` reads text on stdin and writes <outprefix>-N.png pages.
//! Minimal extract of the full internal tool; only the page renderer (beeld.rs) is kept.
use renderer_b::beeld;
use std::io::Read;

const USAGE: &str = "renderer_b beeld <vorm> <outprefix>   text on stdin to pages (png); vorm e.g. 6x2,door";

fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    if let Err(e) = run(&a) {
        eprintln!("renderer_b: {e}");
        std::process::exit(1);
    }
}

fn run(a: &[String]) -> Result<(), String> {
    match (a.first().map(String::as_str), a.get(1), a.get(2)) {
        (Some("beeld"), Some(vorm), Some(uit)) => {
            let v = beeld::Vorm::lees(vorm)?;
            let mut t = String::new();
            std::io::stdin().read_to_string(&mut t).map_err(|e| e.to_string())?;
            for (i, b) in beeld::teken(&t, &v)?.iter().enumerate() {
                let p = format!("{uit}-{}.png", i + 1);
                std::fs::write(&p, &b.png).map_err(|e| e.to_string())?;
                println!("{p}\t{}x{}\t{} tokens\t{} chars\t{} bytes", b.breed, b.hoog, b.tokens(), b.tekens, b.png.len());
            }
            Ok(())
        }
        _ => Err(USAGE.into()),
    }
}
