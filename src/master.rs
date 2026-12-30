//! RatNES host for two-port recordings. One worker runs straight through from power-on.
//! More workers capture overlapping ranges aligned to the existing movie's cadence.
mod wav;
use std::{fs,env,thread,io::{Write,BufWriter},sync::Arc};
use nes::{Input,Nes,PowerOn,Output};
const BASE:usize=3855;
struct Run {
    m:Nes, pos:usize, d:usize, cycle:u64, mix:wav::Resampler,
    pads:Arc<Vec<u8>>, expected:Arc<Vec<u8>>, warmup:bool, prev:u64, gap:u64
}
impl Run {
 fn fork(&self,n:usize)->Self {
    let mut mix=self.mix.place();
    let shift=10006248u64*n as u64;
    if n>0 {mix.push_run([0;5],0,(shift%13125) as u32);mix.samples.clear();}
    Run{m:self.m.clone(),pos:self.pos+87785*n,d:self.d+119122*n,
        cycle:self.cycle+shift,mix,pads:self.pads.clone(),expected:self.expected.clone(),warmup:n>0,prev:0,gap:u64::MAX}
 }
 fn one(&mut self,out:&mut Output){
    let start=self.m.frames();
    while self.m.frames()==start {
        let p=self.pos*2;
        let pads=if p<self.pads.len(){[self.pads[p],self.pads[p+1]]}else{[0,0]};
        let high=self.m.ports.out_strobe;
        if self.cycle>=104795244 && self.d<self.expected.len(){
            let bus=self.m.cpu.pins();
            if bus.write && bus.addr==0x4011 {
                // A cloned checkpoint already holds the outgoing sample of the preceding period. Only the discarded pre-roll begins with this value.
                if !self.warmup {assert_eq!(bus.data&127,self.expected[self.d],"DAC sample {} cycle {}",self.d,self.cycle);}
                self.warmup=false;
                self.d+=1;
            }
        }
        self.m.cycle(Input{pads,reset:false},out);
        self.cycle+=1;
        if high && !self.m.ports.out_strobe {
            self.gap=self.gap.min(self.cycle-self.prev);self.prev=self.cycle;
            assert_eq!(self.m.ports.shift,pads);
            self.pos+=1;
        }
    }
    for s in out.audio.drain(..){self.mix.push(s.pulse1,s.pulse2,s.triangle,s.noise,s.dmc,0);}
 }
 fn film(&mut self,tag:usize,begin:usize,keep:usize,end:usize){
    let mut out=Output::new();out.want_audio=true;
    let file=|s:&str|BufWriter::new(fs::File::create(format!("master/{tag:02}.{s}")).unwrap());
    let mut pictures=file("idx");let mut pcm=file("pcm");let mut log=file("log");
    let mut overlap=file("join");let mut tail=file("tail");
    let mut prev=[255u8;61440];let mut pixels=[0u8;61440];
    for i in begin..end {
        self.one(&mut out);
        if i+32>=keep {
            for (d,&p) in pixels.iter_mut().zip(&out.video.pixels){*d=(p&63) as u8;}
            let bytes=unsafe{std::slice::from_raw_parts(self.mix.samples.as_ptr() as *const u8,self.mix.samples.len()*2)};
            if i>=keep {
                if pixels!=prev {
                    pictures.write_all(&(i as u32).to_le_bytes()).unwrap();
                    pictures.write_all(&pixels).unwrap();prev=pixels;
                }
                pcm.write_all(bytes).unwrap();
            }
            if i<keep || i+32>=end {
                let target=if i<keep {&mut overlap} else {&mut tail};
                for v in [self.pos as u64,self.d as u64,self.cycle,self.m.cpu.pc as u64]{target.write_all(&v.to_le_bytes()).unwrap();}
                target.write_all(&self.m.ram).unwrap();target.write_all(&pixels).unwrap();target.write_all(bytes).unwrap();
            }
        }
        self.mix.samples.clear();
        if (i-begin)%500==0 || i+1==end {
            writeln!(log,"{i} {} {} {} {:04x} {}",self.cycle,self.pos,self.d,self.m.cpu.pc,self.gap).unwrap();
            log.flush().unwrap();
        }
    }
 }
}
fn main(){
    let a:Vec<_>=env::args().collect();
    let threads:usize=a.get(2).map(|v|v.parse().unwrap()).unwrap_or(1);
    let f:usize=fs::read_to_string("length.txt").unwrap().trim().parse().unwrap();
    let pads=Arc::new(fs::read("Hamlet.pads").unwrap());
    let expected=Arc::new(fs::read("dac.bin").unwrap());
    let rom=cart::parse(&fs::read(&a[1]).unwrap()).unwrap();
    let m=Nes::power_on(rom,PowerOn::default()).unwrap();
    let mut r=Run{m,pos:0,d:0,cycle:0,mix:wav::Resampler::new(236250000,11,12),pads,expected,warmup:false,prev:0,gap:u64::MAX};
    fs::create_dir_all("master").unwrap();
    r.film(0,0,0,BASE);
    assert_eq!((r.pos,r.cycle),(94528,114801468));
    let mut jobs=vec![];
    let period=f/336/threads;
    assert!(period>=5);
    for j in 0..threads{
        let skip=(j*period).saturating_sub(3);
        let start=BASE+j*period*336;
        let end=if j+1==threads {f+4864}else{start+period*336};
        let mut run=r.fork(skip);
        jobs.push(thread::Builder::new().stack_size(32<<20).spawn(move||{
            run.film(j+1,BASE+skip*336,start,end);
            if j+1==threads {
                assert_eq!(run.d,run.expected.len());
                assert!(run.pos*2>=run.pads.len() && run.pos*2-run.pads.len()<16);
            }
            eprintln!("finished {} at {} with {} latches and {} DAC samples",j+1,end,run.pos,run.d);
        }).unwrap());
    }
    for job in jobs{job.join().unwrap();}
    for j in 2..=threads {
        let last=fs::read(format!("master/{:02}.tail",j-1)).unwrap();
        let head=fs::read(format!("master/{j:02}.join")).unwrap();
        if head!=last {panic!("overlap mismatch {j}, first unequal byte {:?} lengths {} {}",head.iter().zip(&last).position(|(x,y)|x!=y),head.len(),last.len());}
    }
    fs::write("master/done.txt",format!("{threads}")).unwrap();
}
