#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define ALPHA_SIZE 26

void printFrequency(FILE *in);
void printDecrypt(FILE *in, int a_inv, int b);

//===============================================================

int main(int argc, char **argv) {
    if (argc < 3) {
        fprintf(stderr, "Usage:\n"
                        "  %s <cipher> -f\n"
                        "  %s <cipher> -d <a_inv> <b>\n",
                argv[0], argv[0]);
        return 1;
    }

    FILE *handle = fopen(argv[1], "r");
    if (!handle) {
        perror("fopen");
        return 1;
    }

    if (strcmp(argv[2], "-f") == 0) {
        printFrequency(handle);
    } else if (strcmp(argv[2], "-d") == 0 && argc >= 5) {
        printDecrypt(handle, atoi(argv[3]), atoi(argv[4]));
    } else {
        fprintf(stderr, "Invalid arguments.\n");
        fclose(handle);
        return 1;
    }

    fclose(handle);
    return 0;
}

//===============================================================

// Use for Problems B and D
void printFrequency(FILE *in) {
    int freq[ALPHA_SIZE] = {0};
    int ch = 0;

    // @@ freq_begin
    while ((ch = fgetc(in)) != EOF) {
        if (!isalpha((unsigned char)ch)) { continue; }
        freq[tolower((unsigned char)ch) - 'a']++;
    }

    for (int i = 0; i < ALPHA_SIZE; i++) {
        printf("%c %d\n", i + 'a', freq[i]);
    }
    // @@ freq_end
}

// Use for Problem D: D([a, b], C) = a_inv * (C - b) mod 26
void printDecrypt(FILE *in, int a_inv, int b) {
    int ch = 0;

    // @@ decrypt_begin
    while ((ch = fgetc(in)) != EOF) {
        if (!isalpha((unsigned char)ch)) { continue; }

        int c = tolower((unsigned char)ch) - 'a';
        int p = ((c - b) % ALPHA_SIZE + ALPHA_SIZE) % ALPHA_SIZE;
        p = (p * a_inv) % ALPHA_SIZE;
        printf("%c", p + 'a');
    }
    printf("\n");
    // @@ decrypt_end
}
