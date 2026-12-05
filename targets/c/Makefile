
CC = gcc
CFLAGS = -Wall -Wextra -g -O0

all: vulnerable fixed

vulnerable: vulnerable.c
	$(CC) $(CFLAGS) vulnerable.c -o vulnerable

vulnerable-asan: vulnerable.c
	$(CC) $(CFLAGS) -fsanitize=address -fno-omit-frame-pointer vulnerable.c -o vulnerable-asan

fixed: fixed.c
	$(CC) $(CFLAGS) fixed.c -o fixed

clean:
	rm -f vulnerable vulnerable-asan fixed

.PHONY: all clean
