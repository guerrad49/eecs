#include <ctype.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define TRIALS 20
#define ALPHA_SIZE 26

char *readCipher(FILE *f, size_t *out_len);
double *getAverageIOCs(const char *cipher, size_t len);
void setFrequency(const char *data, size_t start, size_t jump,
                  size_t end, int *freq);
double getIOC(const int *freq);
size_t getBestKeySize(const double *avgs);
int loadEngFrequency(const char *path, double *arr);
size_t setCaesarShift(const char *data, size_t len, char *shifted,
                      size_t start, size_t key, char c);
double getChiSq(const double *edist, size_t size, const int *cfreq);
char getChiMin(const double *arr);
char *getDecrypt(const char *data, size_t len, const char *kword,
                 size_t key_size);

//===============================================================

int main(int argc, char **argv) {
    if (argc < 3) {
        fprintf(stderr, "Usage: %s <cipher_file> <eng_freq_file>\n",
                argv[0]);
        return 1;
    }

    FILE *in = fopen(argv[1], "r");
    if (!in) {
        perror("fopen cipher");
        return 1;
    }

    size_t cipher_len = 0;
    char *cipher = readCipher(in, &cipher_len);
    fclose(in);
    if (!cipher || cipher_len == 0) {
        fprintf(stderr, "Failed to read ciphertext.\n");
        free(cipher);
        return 1;
    }

    double *iocs = getAverageIOCs(cipher, cipher_len);
    size_t key_size = getBestKeySize(iocs);
    printf("Best key size:\t%zu\n", key_size);

    char *keyword = calloc(key_size + 1, sizeof(char));
    size_t max_shift = (cipher_len + key_size - 1) / key_size;
    char *shift = calloc(max_shift + 1, sizeof(char));
    int freq[ALPHA_SIZE] = {0};
    double eng_dist[ALPHA_SIZE] = {0};
    double chi_vals[ALPHA_SIZE] = {0};

    if (!loadEngFrequency(argv[2], eng_dist)) {
        free(cipher);
        free(iocs);
        free(keyword);
        free(shift);
        return 1;
    }

    // @@ chi_loop_begin
    for (size_t k = 0; k < key_size; k++) {
        for (char ltr = 'a'; ltr <= 'z'; ltr++) {
            size_t n = setCaesarShift(cipher, cipher_len, shift,
                                      k, key_size, ltr);
            setFrequency(shift, 0, 1, n, freq);
            chi_vals[ltr - 'a'] = getChiSq(eng_dist, n, freq);
        }

        keyword[k] = getChiMin(chi_vals);
    }
    // @@ chi_loop_end

    printf("Keyword found:\t%s\n", keyword);

    char *plain = getDecrypt(cipher, cipher_len, keyword, key_size);
    printf("Plaintext:\n%s\n", plain);

    free(cipher);
    free(iocs);
    free(shift);
    free(keyword);
    free(plain);
    return 0;
}

//===============================================================

char *readCipher(FILE *f, size_t *out_len) {
    size_t cap = 256;
    size_t len = 0;
    char *data = malloc(cap);
    if (!data) { return NULL; }

    int ch = 0;
    while ((ch = fgetc(f)) != EOF) {
        if (!isalpha((unsigned char)ch)) { continue; }
        if (len + 1 >= cap) {
            cap *= 2;
            char *tmp = realloc(data, cap);
            if (!tmp) {
                free(data);
                return NULL;
            }
            data = tmp;
        }
        data[len++] = (char)tolower((unsigned char)ch);
    }
    data[len] = '\0';
    *out_len = len;
    return data;
}

// @@ ioc_begin
double *getAverageIOCs(const char *cipher, size_t len) {
    double *avgs = calloc(TRIALS, sizeof(double));
    int freq[ALPHA_SIZE] = {0};
    for (size_t k = 1; k <= TRIALS; k++) {
        for (size_t gap = 0; gap < k; gap++) {
            setFrequency(cipher, gap, k, len, freq);
            avgs[k - 1] += getIOC(freq);
        }
        avgs[k - 1] /= (double)k;
    }
    return avgs;
}

void setFrequency(const char *data, size_t start, size_t jump,
                  size_t end, int *freq) {
    memset(freq, 0, ALPHA_SIZE * sizeof(int));
    for (size_t i = start; i < end; i += jump) { freq[data[i] - 'a']++; }
}

double getIOC(const int *freq) {
    double out = 0.0;
    int length = 0;
    for (int i = 0; i < ALPHA_SIZE; i++) { length += freq[i]; }
    for (int i = 0; i < ALPHA_SIZE; i++) {
        out += 1.0 * freq[i] * (freq[i] - 1) / (length * (length - 1));
    }
    return out;
}
// @@ ioc_end

size_t getBestKeySize(const double *avgs) {
    size_t guess = 1;
    double max = avgs[0];
    for (size_t i = 1; i < TRIALS; i++) {
        if (avgs[i] > max) {
            max = avgs[i];
            guess = i + 1;
        }
    }
    return guess;
}

int loadEngFrequency(const char *path, double *arr) {
    FILE *f = fopen(path, "r");
    if (!f) {
        perror("fopen eng_frequency");
        return 0;
    }
    for (int i = 0; i < ALPHA_SIZE; i++) {
        if (fscanf(f, "%lf", &arr[i]) != 1) {
            fclose(f);
            return 0;
        }
    }
    fclose(f);
    return 1;
}

// @@ chi_funcs_begin
size_t setCaesarShift(const char *data, size_t len, char *shifted,
                      size_t start, size_t key, char c) {
    size_t j = 0;
    for (size_t i = start; i < len; i += key, j++) {
        int diff = (data[i] - c + ALPHA_SIZE) % ALPHA_SIZE;
        shifted[j] = (char)('a' + diff);
    }
    shifted[j] = '\0';
    return j;
}

double getChiSq(const double *edist, size_t size, const int *cfreq) {
    double out = 0.0;
    for (int i = 0; i < ALPHA_SIZE; i++) {
        double expect = (double)size * edist[i];
        out += pow(cfreq[i] - expect, 2) / expect;
    }
    return out;
}
// @@ chi_funcs_end

char getChiMin(const double *arr) {
    double min = arr[0];
    int idx = 0;
    for (int i = 1; i < ALPHA_SIZE; i++) {
        if (arr[i] < min) {
            min = arr[i];
            idx = i;
        }
    }
    return (char)(idx + 'a');
}

// @@ decrypt_begin
char *getDecrypt(const char *data, size_t len, const char *kword,
                 size_t key_size) {
    char *ptext = malloc(len + 1);
    for (size_t i = 0; i < len; i++) {
        int diff = (data[i] - kword[i % key_size] + ALPHA_SIZE)
                   % ALPHA_SIZE;
        ptext[i] = (char)('a' + diff);
    }
    ptext[len] = '\0';
    return ptext;
}
// @@ decrypt_end
