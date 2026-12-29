max(1+2,3)*2
# expect ast: (* (max (+ 1 2) 3) 2)
# expect check: OK
# expect static: 6
# expect dynamic: 6