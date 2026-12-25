#!/usr/bin/env python3
import ast
import os
import subprocess
import sys

def get_left_null_vectors(A, q, count=3):
    m = len(A)
    n = len(A[0])
    M = []
    for i in range(m):
        row = list(A[i]) + [1 if j == i else 0 for j in range(m)]
        M.append(row)
    
    lead = 0
    for r in range(m):
        if lead >= n: break
        i = r
        while M[i][lead] == 0:
            i += 1
            if i == m:
                i = r
                lead += 1
                if n == lead: break
        if lead == n: break
        
        M[i], M[r] = M[r], M[i]
        inv = pow(M[r][lead], -1, q)
        for j in range(len(M[r])):
            M[r][j] = (M[r][j] * inv) % q
            
        for i in range(m):
            if i != r:
                factor = M[i][lead]
                for j in range(len(M[i])):
                    M[i][j] = (M[i][j] - factor * M[r][j]) % q
        lead += 1
        
    vectors = []
    for i in range(m):
        if all(M[i][j] == 0 for j in range(n)):
            vectors.append(M[i][n:])
            if len(vectors) == count: break
    return vectors

def solve_system(A, B, q):
    n = len(A)
    M = []
    for i in range(n):
        M.append(list(A[i]) + [B[i]])
        
    for r in range(n):
        if M[r][r] == 0:
            for i in range(r+1, n):
                if M[i][r] != 0:
                    M[i], M[r] = M[r], M[i]
                    break
        if M[r][r] == 0:
            continue
            
        inv = pow(M[r][r], -1, q)
        for j in range(len(M[r])):
            M[r][j] = (M[r][j] * inv) % q
            
        for i in range(n):
            if i != r:
                factor = M[i][r]
                for j in range(len(M[i])):
                    M[i][j] = (M[i][j] - factor * M[r][j]) % q
                    
    s = [M[i][n] for i in range(n)]
    return s

class XorShift32:
    def __init__(self, seed):
        self.state = seed & 0xFFFFFFFF
        if self.state == 0:
            self.state = 1
            
    def next(self):
        self.state ^= (self.state << 13) & 0xFFFFFFFF
        self.state ^= (self.state >> 17) & 0xFFFFFFFF
        self.state ^= (self.state << 5) & 0xFFFFFFFF
        return self.state
        
    def randint(self, a, b):
        return a + (self.next() % (b - a + 1))

def main():
    q = 65537
    samples = []
    
    # Remove old cached seed to ensure we run the C solver!
    if os.path.exists('seed.txt'):
        os.remove('seed.txt')
    
    print("Reading ../public/output.txt...")
    try:
        with open(r'D:\CTF\The_Oracles_Lattice\public\output.txt', 'r') as f:
            for line in f:
                line = line.strip()
                if line.startswith('a = '):
                    a = ast.literal_eval(line[4:])
                elif line.startswith('b = '):
                    b = ast.literal_eval(line[4:])
                    samples.append((a, b))
    except FileNotFoundError:
        print("Could not find output.txt.")
        return
                
    m = 265
    samples = samples[:m]
    A = [s[0] for s in samples]
    B = [s[1] for s in samples]
    n = len(A[0])
    
    print("Finding null vectors for A^T...")
    null_vecs = get_left_null_vectors(A, q, count=3)
    if len(null_vecs) < 3:
        print(f"Failed to find enough null vectors. Found {len(null_vecs)}, need 3.")
        return
        
    targets = []
    for v in null_vecs:
        targets.append(sum(v[i] * B[i] for i in range(m)) % q)
    
    print("Writing data for C solver...")
    with open('data.txt', 'w') as f:
        f.write(f"{m}\n")
        for v in null_vecs:
            f.write(" ".join(str(x) for x in v) + "\n")
        f.write(" ".join(str(x) for x in targets) + "\n")
        
    if not os.path.exists('brute.exe') and not os.path.exists('brute'):
        print("Compiling brute.c to brute.exe...")
        try:
            subprocess.run(['gcc', '-O3', 'brute.c', '-o', 'brute.exe'])
        except FileNotFoundError:
            print("[!] GCC not found. Please compile brute.c manually (e.g., using clang or MSVC).")
            print("[!] Then run the compiled executable to generate seed.txt, and re-run this script.")
            if not os.path.exists('seed.txt'):
                return
        
    if not os.path.exists('seed.txt'):
        print("Running C solver...")
        try:
            subprocess.run(['brute.exe'] if os.name == 'nt' else ['./brute.exe'])
        except FileNotFoundError:
            try:
                subprocess.run(['./brute'])
            except FileNotFoundError:
                print("[!] Could not execute the C solver automatically. Please run it manually to generate seed.txt.")
                return
            
    if not os.path.exists('seed.txt'):
        print("C solver failed to find seed.")
        return
        
    with open('seed.txt', 'r') as f:
        found_seed = int(f.read().strip())
        
    print(f"\nProceeding with seed: {found_seed}")
    print(f"Re-generating exact error vectors for the first {n} samples...")
    noise_gen = XorShift32(found_seed)
    E_exact = [noise_gen.randint(-100, 100) for _ in range(n)]
    
    print("Removing noise from the samples...")
    B_prime = [(B[i] - E_exact[i]) % q for i in range(n)]
    A_square = [A[i] for i in range(n)]
    
    print("Solving linear system to recover the flag...")
    s = solve_system(A_square, B_prime, q)
    
    # Safely convert recovered values to string
    flag_bytes = bytes([c % 256 for c in s])
    try:
        flag = flag_bytes.decode('utf-8')
        print("\nRecovered Flag:")
        print(flag)
    except UnicodeDecodeError:
        print("\nRecovered bytes (could not decode to utf-8):")
        print(flag_bytes)

if __name__ == "__main__":
    main()
