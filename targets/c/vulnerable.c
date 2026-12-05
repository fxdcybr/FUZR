/*
 * Intentionally vulnerable educational target.
 * Run only locally in the isolated FUZR lab.
 */
#include <stdio.h>
#include <string.h>

int main(void) {
    char input[1024];
    char username[16];

    if (fgets(input, sizeof(input), stdin) == NULL) {
        return 0;
    }

    /* Deliberately unsafe: input may exceed username's 16-byte capacity. */
    strcpy(username, input);
    printf("Welcome, %s\n", username);
    return 0;
}
