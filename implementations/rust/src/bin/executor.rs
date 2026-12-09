//! Executing node (B) for the RFC-0001 local exchange.
//!
//! Listens on an ephemeral IPv4 loopback port, prints the port on stdout once
//! it is listening, serves one connection, and exits when the requester closes
//! it. Malformed requests are skipped and reported on stderr only.

use std::io::{self, Read, Write};
use std::net::{Ipv4Addr, TcpListener};

use doran::executor::{rfc_0001_executor, Outcome};
use doran::framing::{encode, LineDecoder};

fn main() -> io::Result<()> {
    let listener = TcpListener::bind((Ipv4Addr::LOCALHOST, 0))?;
    println!("{}", listener.local_addr()?.port());
    io::stdout().flush()?;

    let (mut stream, _) = listener.accept()?;
    let executor = rfc_0001_executor();
    let mut decoder = LineDecoder::new();
    let mut buffer = [0u8; 4096];

    loop {
        let read = stream.read(&mut buffer)?;
        if read == 0 {
            if !decoder.pending().is_empty() {
                eprintln!("Connection closed before LF; trailing bytes ignored");
            }
            return Ok(());
        }
        for line in decoder.push(&buffer[..read]) {
            match executor.handle_line(&line) {
                Outcome::Reply(message) => {
                    stream.write_all(&encode(&message))?;
                    stream.flush()?;
                }
                Outcome::Ignored(reason) => eprintln!("Malformed request ignored: {reason}"),
            }
        }
    }
}
