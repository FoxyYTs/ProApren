

fn main() {
    let z = 10;
    let x = {
        let y = 10;
        dbg!(y);
        z - y
    };
    dbg!(x);
}
