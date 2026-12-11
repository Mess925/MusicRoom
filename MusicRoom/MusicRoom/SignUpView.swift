//
//  SignUpView.swift
//  MusicRoom
//
//  Created by Han Min Thant on 2/9/26.
//


import Foundation
import SwiftUI

struct SignUpView: View {
    @Binding var appState: AppState

    @State private var email = ""
    @State private var password = ""
    @State private var confirmPassword = ""
    @State private var isLoading = false
    @State private var errorMessage: String?
    @Environment(Session.self) private var session

    private var trimmedEmail: String { email.trimmingCharacters(in: .whitespaces) }

    private var problem: String? {
        if !trimmedEmail.isEmpty && !(trimmedEmail.contains("@") && trimmedEmail.contains(".")) {
            return "Enter a valid email address."
        }
        if !password.isEmpty && password.count < 8 {
            return "Password must be at least 8 characters."
        }
        if password.count > 128 {
            return "Password must be at most 128 characters."
        }
        if !confirmPassword.isEmpty && confirmPassword != password {
            return "Passwords don't match."
        }
        return nil
    }

    private var canSubmit: Bool {
        problem == nil && !trimmedEmail.isEmpty && !password.isEmpty && !confirmPassword.isEmpty
    }
    
    private func signUp() async {
        isLoading = true
        errorMessage = nil
        
        do {
            try await session.signUp(email: trimmedEmail, password: password)
                appState = .profileSetup
        }
        catch APIError.server(status: 409) {
            errorMessage = "An account with this e-mail already exists."
        }
        catch APIError.server(status: 422) {
            errorMessage = "The server didn't accept that email or password."
        }
        catch {
            errorMessage = "Could not reach the server. Please try again later."
        }
        isLoading = false
    }
    
    var body: some View {
        ZStack {
                CustomColors.background
                    .ignoresSafeArea()
                
                ScrollView {
                    VStack(alignment: .leading, spacing: 24) {
                        VStack(alignment: .leading, spacing: 8) {
                            Text("Create Account")
                                .font(.system(size: 28, weight: .bold, design: .serif))
                                .foregroundStyle(CustomColors.textPrimary)
                            
                            Text("Start enjoying music with your friends")
                                .font(.subheadline)
                                .foregroundStyle(CustomColors.textSecondary)
                        }
                        .padding(.top, 24)
                        
                        VStack(spacing: 16) {
                            VStack(alignment: .leading, spacing: 6) {
                                Text("Email")
                                    .font(.footnote)
                                    .foregroundStyle(CustomColors.textSecondary)
                                
                                TextField("you@example.com", text: $email)
                                    .textInputAutocapitalization(.never)
                                    .keyboardType(.emailAddress)
                                    .autocorrectionDisabled()
                                    .padding()
                                    .background(CustomColors.backgroundSecondary)
                                    .clipShape(RoundedRectangle(cornerRadius: 12))
                            }
                            
                            VStack(alignment: .leading, spacing: 6) {
                                Text("Password")
                                    .font(.footnote)
                                    .foregroundStyle(CustomColors.textSecondary)
                                
                                SecureField("Create a password", text: $password)
                                    .padding()
                                    .background(CustomColors.backgroundSecondary)
                                    .clipShape(RoundedRectangle(cornerRadius: 12))
                            }
                            
                            VStack(alignment: .leading, spacing: 6) {
                                Text("Confirm Password")
                                    .font(.footnote)
                                    .foregroundStyle(CustomColors.textSecondary)
                                
                                SecureField("Re-enter your password", text: $confirmPassword)
                                    .padding()
                                    .background(CustomColors.backgroundSecondary)
                                    .clipShape(RoundedRectangle(cornerRadius: 12))
                            }

                            if let problem {
                                Text(problem)
                                    .font(.footnote)
                                    .foregroundStyle(.red)
                                    .frame(maxWidth: .infinity, alignment: .leading)
                            }
                            if let errorMessage {
                                Text(errorMessage)
                                    .font(.footnote)
                                    .foregroundStyle(.red)
                                    .frame(maxWidth: .infinity, alignment: .leading)
                            }
                        }

                        Button { Task { await signUp()}
                        } label: {
                            Group {
                                if isLoading {
                                    ProgressView()
                                        .tint(.white)
                                }
                                else {
                                    Text("Create Account")
                                        .fontWeight(.medium)
                                }
                            }
                                .frame(maxWidth: .infinity)
                                .padding()
                                .background(CustomColors.accentPrimary.opacity(canSubmit ? 1 : 0.4))
                                .foregroundStyle(.white)
                                .clipShape(RoundedRectangle(cornerRadius: 12))
                        }
                        .disabled(!canSubmit || isLoading)
                        
                        HStack(spacing: 4) {
                            Text("Already have an account?")
                                .foregroundStyle(CustomColors.textSecondary)
                            NavigationLink{
                                SignInView(appState: $appState)
                            } label: {
                                Text("Sign in")
                                    .foregroundStyle(CustomColors.accentPrimary)
                                    .fontWeight(.semibold)
                                    .underline(true, pattern: .dash, color: CustomColors.accentPrimary)
                            }
                        }
                        .font(.footnote)
                        .frame(maxWidth: .infinity)
                    }
                    .padding(.horizontal, 24)
                }
            }
    }
}

#Preview {
    SignUpView(appState: .constant(.welcome))
        .environment(Session())
}
