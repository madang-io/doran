//! Run the requesting side of RFC-0001 against a local executor.

use std::io;
use std::net::{Ipv4Addr, SocketAddr, TcpStream};
use std::num::NonZeroU16;
use std::time::Duration;

fn main() -> io::Result<()> {
    let mut args = std::env::args().skip(1);
    let port = match (args.next().as_deref(), args.next(), args.next()) {
        (Some("--port"), Some(value), None) => value.parse::<NonZeroU16>().ok(),
        _ => None,
    }
    .ok_or_else(|| io::Error::new(io::ErrorKind::InvalidInput, "Usage: requester --port PORT"))?;
    let address = SocketAddr::from((Ipv4Addr::LOCALHOST, port.get()));
    let timeout = Duration::from_secs(5);
    let stream = TcpStream::connect_timeout(&address, timeout)?;
    stream.set_read_timeout(Some(timeout))?;
    stream.set_write_timeout(Some(timeout))?;
    for reply in doran::requester::run(stream)? {
        println!("{reply}");
    }
    Ok(())
}
