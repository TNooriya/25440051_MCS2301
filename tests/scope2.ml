let factor = 2 in
let fun mult(n) = n * factor in
let factor = 10 in
if mult(4) < 20 then mult(3) else 0
# expect check: OK
# expect static: 6
# expect dynamic: 0
