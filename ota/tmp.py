
from contextlib import contextmanager

@contextmanager
def my_contex():
    try:
        a = 1
        raise Exception()
        yield
    finally:
        print(f'c finally')

with my_contex():
    print(f'in context')
else:
    print(f'out context')



print(f'end')