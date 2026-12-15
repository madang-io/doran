//! Rust implementation of the DORAN messaging rules.
//!
//! This crate is written from `spec/messaging.md` and RFC-0001, separately from
//! the Python reference implementation, so the two can check each other.
//! It provides the requester (A) and executor (B) for the RFC-0001 local
//! exchange over LF-delimited JSON on TCP.
//!
//! The message handling in [`framing`] and [`executor`] does no I/O. Transports
//! such as TCP or a serial link feed bytes in and write replies out.

pub mod executor;
pub mod framing;
mod json_profile;
pub mod requester;
