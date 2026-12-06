use representation_companion::*;

#[test]
fn packing_exhaustive() {
    let mut seen = [false; 256];
    for a in Trit::ALL { for b in Trit::ALL { for c in Trit::ALL {
        for d in Trit::ALL { for e in Trit::ALL {
            let t = [a,b,c,d,e]; let byte = pack_5_trits(t);
            assert!(!seen[byte as usize]); seen[byte as usize] = true;
            assert_eq!(unpack_5_trits(byte), Ok(t));
        }}
    }}}
    assert!(seen[..243].iter().all(|&v| v));
    for b in 243u8..=255 { assert_eq!(unpack_5_trits(b), Err(Error::InvalidByte(b))); }
    assert_eq!(pack_5_trits([Trit::Zero; 5]), 121);
    assert_eq!(pack_5_trits([Trit::Pos,Trit::Neg,Trit::Neg,Trit::Neg,Trit::Neg]), 2);
}
#[test]
fn flips_exhaustive() {
    assert_eq!(flip_counts(), [1,1,3,3,13,13,13,13]);
    assert_eq!(flip_counts().iter().sum::<usize>(), 60);
    assert_eq!(243 * 8, 1944);
    // Reverse-edge enumeration independently checks the count.
    let reverse = (243u8..=255).map(|b| (0..8).filter(|&k| b ^ (1 << k) <= 242).count()).sum::<usize>();
    assert_eq!(reverse, 60);
}
#[test]
fn rational_canonical_and_failures() {
    type R = Rational<8>;
    assert_eq!(R::new(0,-20).unwrap().pair(), (0,1));
    assert_eq!(R::new(6,-8).unwrap().pair(), (-3,4));
    assert_eq!(R::new(512,512).unwrap().pair(), (1,1));
    assert_eq!(R::new(1,0), Err(Error::ZeroDenominator));
    assert_eq!(Rational::<0>::new(1,1), Err(Error::InvalidBits));
    assert_eq!(Rational::<32>::new(1,1), Err(Error::InvalidBits));
    assert_eq!(R::new(255,1).unwrap().checked_add(R::new(1,1).unwrap()), Err(Error::RationalOutOfRange));
    assert_eq!(R::new(1,255).unwrap().checked_add(R::new(1,254).unwrap()), Err(Error::RationalOutOfRange));
    assert_eq!(R::new(1,2).unwrap().checked_div(R::new(0,1).unwrap()), Err(Error::DivisionByZero));
    // Failure depends on parenthesization, even though exact final value fits.
    let a = R::new(255,1).unwrap(); let b = R::new(1,1).unwrap(); let c = R::new(-1,1).unwrap();
    assert_eq!(a.checked_add(b).and_then(|v| v.checked_add(c)), Err(Error::RationalOutOfRange));
    assert_eq!(a.checked_add(b.checked_add(c).unwrap()), Ok(a));
}
#[test]
fn rational_small_domain_against_cross_products() {
    type R = Rational<5>;
    // Independent oracle verifies reduced-value equality and exact fit/failure.
    fn oracle(p: i128, q: i128) -> Result<(i64,i64), Error> {
        let mut a=p.abs(); let mut b=q;
        while b!=0 { let r=a%b; a=b; b=r; }
        let (p,q)=(p/a,q/a);
        if p.abs()>31 || q>31 { Err(Error::RationalOutOfRange) } else { Ok((p as i64,q as i64)) }
    }
    for p in -8..=8 { for q in 1..=8 { for r in -8..=8 { for s in 1..=8 {
        let a=R::new(p,q).unwrap(); let b=R::new(r,s).unwrap();
        assert_eq!(a.checked_add(b).map(|v|v.pair()), oracle(p as i128*s as i128+r as i128*q as i128,q as i128*s as i128));
        assert_eq!(a.checked_sub(b).map(|v|v.pair()), oracle(p as i128*s as i128-r as i128*q as i128,q as i128*s as i128));
        assert_eq!(a.checked_mul(b).map(|v|v.pair()), oracle(p as i128*r as i128,q as i128*s as i128));
        if r!=0 {
            let sign=if r<0 {-1} else {1};
            assert_eq!(a.checked_div(b).map(|v|v.pair()), oracle(p as i128*s as i128*sign,q as i128*(r as i128).abs()));
        }
    }}}}
}
#[test]
fn projection_examples() {
    assert_eq!(threshold(-3,2), Ok(Trit::Neg));
    assert_eq!(threshold(-2,2), Ok(Trit::Zero));
    assert_eq!(threshold(2,2), Ok(Trit::Zero));
    assert_eq!(threshold(3,2), Ok(Trit::Pos));
    assert_eq!(threshold(0,0), Err(Error::InvalidThreshold));
    assert_eq!(threshold(0,i64::MIN), Err(Error::InvalidThreshold));
    assert_eq!(clip(clip(1+1)-1), 0);
    assert_eq!(clip(1+clip(1-1)), 1);
    assert_eq!(clip(1+1-1), 1);
}
fn agree(w: &[Trit], x: &[i8]) {
    let r=dot_reference(w,x);
    assert_eq!(dot_scalar(w,x),r);
    assert_eq!(dot_tree(w,x),r);
    assert_eq!(dot_table(&pack_weights(w),x),r);
}
#[test]
fn dot_all_short_inputs() {
    // Every length <= 3 over ternary weights and representative extreme activations.
    let alphabet=[-127,-1,0,1,127];
    for n in 0..=3u32 {
        for code in 0..15usize.pow(n) {
            let mut code=code; let mut w=Vec::new(); let mut x=Vec::new();
            for _ in 0..n { let k=code%15; code/=15; w.push(Trit::ALL[k%3]); x.push(alphabet[k/3]); }
            agree(&w,&x);
        }
    }
}
#[test]
fn dot_mixed_and_error_paths() {
    for n in [4,5,6,9,10,11,999,10000] {
        let w:Vec<_>=(0..n).map(|i|Trit::ALL[i%3]).collect();
        let x:Vec<_>=(0..n).map(|i|((i*37)%255) as i16-127).map(|v|v as i8).collect();
        agree(&w,&x);
    }
    assert_eq!(dot_scalar(&[Trit::Pos],&[]),Err(Error::LengthMismatch));
    for f in [dot_reference, dot_scalar, dot_tree] {
        assert_eq!(f(&[Trit::Neg],&[-128]),Err(Error::InvalidActivation(0)));
    }
    assert_eq!(dot_table(&[243],&[1]),Err(Error::InvalidByte(243)));
    assert_eq!(dot_table(&[],&[1]),Err(Error::LengthMismatch));
    assert_eq!(dot_table(&[pack_5_trits([Trit::Pos;5])],&[1]),Err(Error::LengthMismatch));
    assert_eq!(dot_table(&[121],&[-128]),Err(Error::InvalidActivation(0)));
}
#[test]
fn dot_full_boundary_and_rejection() {
    let n=MAX_DOT_LEN_SYMMETRIC;
    assert_eq!(n,16_909_320);
    assert_eq!(MAX_DOT_LEN_ASYMMETRIC,16_777_215);
    // One shared allocation per operand; tree uses only a logarithmic stack.
    let mut w=vec![Trit::Pos;n+1]; let x=vec![127;n+1];
    agree(&w[..n],&x[..n]);
    assert_eq!(dot_reference(&w[..n],&x[..n]),Ok(2_147_483_640));
    for f in [dot_reference,dot_scalar,dot_tree] {
        assert_eq!(f(&w,&x),Err(Error::LengthExceedsBound));
    }
    assert_eq!(dot_table(&pack_weights(&w),&x),Err(Error::LengthExceedsBound));
    w.fill(Trit::Neg);
    agree(&w[..n],&x[..n]);
    assert_eq!(dot_reference(&w[..n],&x[..n]),Ok(-2_147_483_640));
    // Mathematical out-of-domain counterexample, not an execution of rejected DOT.
    assert_eq!((n as i64+1)*127,2_147_483_767);
    assert!(i32::try_from((n as i64+1)*127).is_err());
    assert_eq!((1i64<<24)*128,i32::MAX as i64+1);
    assert_eq!((MAX_DOT_LEN_ASYMMETRIC as i64)*128,i32::MAX as i64-127);
}
