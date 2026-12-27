//! Timing adapters. Unsafe boundary only used with validated packed buffers
//! in run.py. No part of this crate is linked by Framegate.
use image::GrayImage;
use imageproc::contrast::{ThresholdType, threshold_mut};
use wide::u8x32;

#[unsafe(no_mangle)]
pub extern "C" fn scratch(w: u32, h: u32) -> *mut GrayImage {
    Box::into_raw(Box::new(GrayImage::new(w, h)))
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn release_scratch(p: *mut GrayImage) {
    unsafe { drop(Box::from_raw(p)) };
}

#[derive(Default)]
struct Bounds {
    count: u64,
    x0: usize,
    y0: usize,
    x1: usize,
    y1: usize,
}
impl Bounds {
    #[inline(always)]
    fn update(&mut self, n: u32, lo: usize, hi: usize, y: usize) {
        self.count += n as u64;
        self.x0 = self.x0.min(lo);
        self.x1 = self.x1.max(hi);
        self.y0 = self.y0.min(y);
        self.y1 = y + 1;
    }
}

#[inline(always)]
fn mask(a: &[u8], b: &[u8], t: u8) -> u64 {
    let x = u8x32::from_array(a[..32].try_into().unwrap());
    let y = u8x32::from_array(b[..32].try_into().unwrap());
    (x.saturating_sub(y) | y.saturating_sub(x))
        .simd_gt(u8x32::splat(t))
        .to_bitmask() as u64
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn measure(
    a: *const u8,
    b: *const u8,
    w: usize,
    h: usize,
    c: usize,
    t: u8,
    scratch: *mut GrayImage,
    output: *mut u64,
) {
    // All benchmark widths are multiples of 32.
    assert!(w % 32 == 0 && (c == 1 || c == 3));
    let a = unsafe { std::slice::from_raw_parts(a, w * h * c) };
    let b = unsafe { std::slice::from_raw_parts(b, w * h * c) };
    let mut s = Bounds {
        x0: w,
        y0: h,
        ..Default::default()
    };
    if !scratch.is_null() {
        let gray = unsafe { &mut *scratch };
        for ((x, y), dst) in a
            .chunks_exact(c)
            .zip(b.chunks_exact(c))
            .zip(gray.iter_mut())
        {
            let d = x[0].abs_diff(y[0]);
            *dst = if c == 1 {
                d
            } else {
                d.max(x[1].abs_diff(y[1])).max(x[2].abs_diff(y[2]))
            };
        }
        threshold_mut(gray, t, ThresholdType::Binary);
        for (y, row) in gray.chunks_exact(w).enumerate() {
            let count = row.iter().map(|&p| (p != 0) as u32).sum();
            if count > 0 {
                s.update(
                    count,
                    row.iter().position(|&p| p != 0).unwrap(),
                    row.iter().rposition(|&p| p != 0).unwrap() + 1,
                    y,
                );
            }
        }
    } else {
        for (y, (a, b)) in a.chunks_exact(w * c).zip(b.chunks_exact(w * c)).enumerate() {
            for (k, (a, b)) in a
                .chunks_exact(32 * c)
                .zip(b.chunks_exact(32 * c))
                .enumerate()
            {
                let x = 32 * k;
                let l = mask(a, b, t);
                if c == 1 {
                    if l != 0 {
                        s.update(
                            l.count_ones(),
                            x + l.trailing_zeros() as usize,
                            x + 64 - l.leading_zeros() as usize,
                            y,
                        );
                    }
                } else {
                    let m = mask(&a[32..], &b[32..], t);
                    let r = mask(&a[64..], &b[64..], t);
                    for (i, v) in [l | (m << 32), (m >> 16) | (r << 16)]
                        .into_iter()
                        .enumerate()
                    {
                        let bits = (v | (v >> 1) | (v >> 2)) & 0x249249249249;
                        if bits != 0 {
                            let start = x + 16 * i;
                            s.update(
                                bits.count_ones(),
                                start + bits.trailing_zeros() as usize / 3,
                                start + 1 + (63 - bits.leading_zeros() as usize) / 3,
                                y,
                            );
                        }
                    }
                }
            }
        }
    }
    let record = if s.count == 0 {
        [0; 5]
    } else {
        [
            s.count,
            s.x0 as u64,
            s.y0 as u64,
            (s.x1 - s.x0) as u64,
            (s.y1 - s.y0) as u64,
        ]
    };
    unsafe { std::ptr::copy_nonoverlapping(record.as_ptr(), output, 5) };
}
