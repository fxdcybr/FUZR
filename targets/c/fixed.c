/* Safer counterpart for the FUZR before/after comparison. */
#include <stdio.h>
#include <string.h>

int main(void) {
    char input[1024];
    char username[16];

    if (fgets(input, sizeof(input), stdin) == NULL) {
        return 0;
    }

    input[strcspn(input, "\n")] = '\0';
    if (strlen(input) >= sizeof(username)) {
        fprintf(stderr, "Input rejected: username is too long.\n");
        return 1;
    }

    memcpy(username, input, strlen(input) + 1);
    printf("Welcome, %s\n", username);
    return 0;
}
