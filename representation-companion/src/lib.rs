//! Reference semantics for Representation Is Not Execution.
//! No dependencies, unsafe code, network access, or external tools at runtime.
#![forbid(unsafe_code)]

/// Balanced ternary digit. Numeric meaning is separate from byte encoding.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
#[repr(i8)]
pub enum Trit { Neg = -1, Zero = 0, Pos = 1 }
impl Trit {
    pub const ALL: [Self; 3] = [Self::Neg, Self::Zero, Self::Pos];
    pub const fn as_i32(self) -> i32 { self as i32 }
}
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Error {
    InvalidByte(u8), LengthMismatch, LengthExceedsBound,
    InvalidActivation(usize), ArithmeticOverflow, InvalidBits,
    ZeroDenominator, RationalOutOfRange, DivisionByZero,
    InvalidThreshold,
}
impl std::fmt::Display for Error {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "{self:?}")
    }
}
impl std::error::Error for Error {}

/// phi(t) = sum((t[j]+1)*3^j); t[0] is least significant.
pub const fn pack_5_trits(t: [Trit; 5]) -> u8 {
    let mut n = 0u16;
    let mut power = 1u16;
    let mut j = 0;
    while j < 5 {
        n += ((t[j] as i8 + 1) as u16) * power;
        power *= 3;
        j += 1;
    }
    n as u8
}
pub const fn unpack_5_trits(byte: u8) -> Result<[Trit; 5], Error> {
    if byte > 242 { return Err(Error::InvalidByte(byte)); }
    let mut n = byte;
    let mut t = [Trit::Zero; 5];
    let mut j = 0;
    while j < 5 {
        t[j] = match n % 3 { 0 => Trit::Neg, 1 => Trit::Zero, _ => Trit::Pos };
        n /= 3;
        j += 1;
    }
    Ok(t)
}
/// Number of invalid-code detections for each bit position, across valid bytes.
pub fn flip_counts() -> [usize; 8] {
    let mut out = [0; 8];
    for b in 0u8..=242 {
        for (bit, count) in out.iter_mut().enumerate() {
            if unpack_5_trits(b ^ (1u8 << bit)).is_err() { *count += 1; }
        }
    }
    out
}

/// Canonical bounded rational. B counts magnitude bits; sign is separate.
/// 1 <= B <= 31 ensures all binary-operation intermediates fit in i128.
/// Bounds apply AFTER reduction; intermediate storage is deliberately wider.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Rational<const B: u32> { p: i64, q: i64 }
fn gcd(mut a: i128, mut b: i128) -> i128 {
    while b != 0 { let r = a % b; a = b; b = r; }
    a
}
impl<const B: u32> Rational<B> {
    pub fn new(p: i64, q: i64) -> Result<Self, Error> {
        Self::reduced(p as i128, q as i128)
    }
    fn reduced(mut p: i128, mut q: i128) -> Result<Self, Error> {
        if !(1..=31).contains(&B) { return Err(Error::InvalidBits); }
        if q == 0 { return Err(Error::ZeroDenominator); }
        if q < 0 { p = -p; q = -q; }
        let g = gcd(p.abs(), q);
        p /= g; q /= g;
        let limit = (1i128 << B) - 1;
        if p.abs() > limit || q > limit { return Err(Error::RationalOutOfRange); }
        Ok(Self { p: p as i64, q: q as i64 })
    }
    pub const fn pair(self) -> (i64, i64) { (self.p, self.q) }
    pub fn checked_add(self, rhs: Self) -> Result<Self, Error> {
        Self::reduced(self.p as i128 * rhs.q as i128 + rhs.p as i128 * self.q as i128,
                      self.q as i128 * rhs.q as i128)
    }
    pub fn checked_sub(self, rhs: Self) -> Result<Self, Error> {
        Self::reduced(self.p as i128 * rhs.q as i128 - rhs.p as i128 * self.q as i128,
                      self.q as i128 * rhs.q as i128)
    }
    pub fn checked_mul(self, rhs: Self) -> Result<Self, Error> {
        Self::reduced(self.p as i128 * rhs.p as i128, self.q as i128 * rhs.q as i128)
    }
    pub fn checked_div(self, rhs: Self) -> Result<Self, Error> {
        if rhs.p == 0 { return Err(Error::DivisionByZero); }
        Self::reduced(self.p as i128 * rhs.q as i128, self.q as i128 * rhs.p as i128)
    }
}
/// Integer-domain threshold with an inclusive dead zone [-tau,tau].
pub fn threshold(z: i64, tau: i64) -> Result<Trit, Error> {
    if tau <= 0 { return Err(Error::InvalidThreshold); }
    Ok(if z < -tau { Trit::Neg } else if z > tau { Trit::Pos } else { Trit::Zero })
}
/// Integer-domain clipping; output is ternary because the input is integer.
pub fn clip(z: i64) -> i64 { z.clamp(-1, 1) }

pub const MAX_DOT_LEN_SYMMETRIC: usize = (i32::MAX as usize) / 127;
pub const MAX_DOT_LEN_ASYMMETRIC: usize = (i32::MAX as usize) / 128;
fn validate(n: usize, x: &[i8]) -> Result<(), Error> {
    if n != x.len() { return Err(Error::LengthMismatch); }
    if n > MAX_DOT_LEN_SYMMETRIC { return Err(Error::LengthExceedsBound); }
    if let Some(i) = x.iter().position(|&a| a == -128) { return Err(Error::InvalidActivation(i)); }
    Ok(())
}
/// Independent exact integer reference: i64 accumulator, then checked narrowing.
/// Domain restriction ensures this exact sum and all subset sums fit i32.
pub fn dot_reference(w: &[Trit], x: &[i8]) -> Result<i32, Error> {
    validate(w.len(), x)?;
    let sum: i64 = w.iter().zip(x).map(|(&a, &b)| a as i64 * b as i64).sum();
    i32::try_from(sum).map_err(|_| Error::ArithmeticOverflow)
}
/// Scalar sign-selection implementation with checked i32 partial sums.
pub fn dot_scalar(w: &[Trit], x: &[i8]) -> Result<i32, Error> {
    validate(w.len(), x)?;
    w.iter().zip(x).try_fold(0i32, |s, (&a, &b)| {
        let term = match a { Trit::Neg => -(b as i32), Trit::Zero => 0, Trit::Pos => b as i32 };
        s.checked_add(term).ok_or(Error::ArithmeticOverflow)
    })
}
/// Reverse-order recursive balanced reduction, O(log n) stack and no products Vec.
pub fn dot_tree(w: &[Trit], x: &[i8]) -> Result<i32, Error> {
    validate(w.len(), x)?;
    fn reduce(w: &[Trit], x: &[i8]) -> Result<i32, Error> {
        match w.len() {
            0 => Ok(0),
            1 => Ok(w[0].as_i32() * x[0] as i32),
            n => {
                let m = n / 2;
                let right = reduce(&w[m..], &x[m..])?;
                let left = reduce(&w[..m], &x[..m])?;
                right.checked_add(left).ok_or(Error::ArithmeticOverflow)
            }
        }
    }
    reduce(w, x)
}
/// Pack an arbitrary-length vector. Last byte is padded with Zero trits.
/// Original length is supplied by the activation vector to dot_table.
pub fn pack_weights(w: &[Trit]) -> Vec<u8> {
    w.chunks(5).map(|c| {
        let mut t = [Trit::Zero; 5]; t[..c.len()].copy_from_slice(c); pack_5_trits(t)
    }).collect()
}
/// Table-driven packed DOT. Requires exact byte count, valid bytes, canonical
/// zero padding, and the same activation/length domain as the other DOT APIs.
/// Decoder table construction is included here; this is not a speed benchmark.
pub fn dot_table(bytes: &[u8], x: &[i8]) -> Result<i32, Error> {
    validate(x.len(), x)?;
    if bytes.len() != x.len() / 5 + usize::from(x.len() % 5 != 0) { return Err(Error::LengthMismatch); }
    let mut table = [[Trit::Zero; 5]; 243];
    for (b, row) in table.iter_mut().enumerate() { *row = unpack_5_trits(b as u8)?; }
    let mut sum = 0i32;
    for (group, &b) in bytes.iter().enumerate() {
        if b > 242 { return Err(Error::InvalidByte(b)); }
        for (j, &t) in table[b as usize].iter().enumerate() {
            let i = group * 5 + j;
            if i < x.len() {
                sum = sum.checked_add(t.as_i32() * x[i] as i32).ok_or(Error::ArithmeticOverflow)?;
            } else if t != Trit::Zero { return Err(Error::LengthMismatch); }
        }
    }
    Ok(sum)
}
