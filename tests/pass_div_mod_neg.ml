(0-7)/2 + (0-7)%2
# expect ast: (+ (/ (- 0 7) 2) (% (- 0 7) 2))
# expect check: OK
# expect static: -4
# expect dynamic: -4