# zzzz_ios_last.rpy
#
# Sorts after every other script, so this early block runs once all of MAS
# has been loaded (and compiled). See mas_ios_finish_load in 00ios.rpy.

python early:
    mas_ios_finish_load()
