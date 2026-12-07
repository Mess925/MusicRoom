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
    @Environment(Session.self) private var session

    private var trimmedEmail: String { email.trimmingCharacters(in: .whitespaces) }

    /// The first thing wrong with the form, or nil when it's ready to submit.
    /// Only shown for fields the user has started typing in.
    private var problem: String? {
        if !trimmedEmail.isEmpty && !(trimmedEmail.contains("@") && trimmedEmail.contains(".")) {
            return "Enter a valid email address."
        }
        if !password.isEmpty && password.count < 8 {
            return "Password must be at least 8 characters."
        }
        if !confirmPassword.isEmpty && confirmPassword != password {
            return "Passwords don't match."
        }
        return nil
    }

    private var canSubmit: Bool {
        problem == nil && !trimmedEmail.isEmpty && !password.isEmpty && !confirmPassword.isEmpty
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
                        }

                        Button {
                            // Stub — later: POST /auth/signup, and only move on
                            // once the server says the account was created.
                            session.email = trimmedEmail
                            // Deferred to the next run loop tick — same reason
                            // as SignInView's Sign In button.
                            DispatchQueue.main.async {
                                appState = .profileSetup
                            }
                        } label: {
                            Text("Create Account")
                                .fontWeight(.medium)
                                .frame(maxWidth: .infinity)
                                .padding()
                                .background(CustomColors.accentPrimary.opacity(canSubmit ? 1 : 0.4))
                                .foregroundStyle(.white)
                                .clipShape(RoundedRectangle(cornerRadius: 12))
                        }
                        .disabled(!canSubmit)
                        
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
