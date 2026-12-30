let base = 5 in
let fun addBase(x) = x + base in
let base = 20 in
addBase(3)
# expect ast:(let base 5 (fun addBase x (+ x base) (let base 20 (call addBase 3))))
# expect check: OK
# expect static: 8
# expect dynamic: 23
