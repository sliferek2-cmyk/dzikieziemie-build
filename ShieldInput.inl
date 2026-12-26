    // Isolated input replay. The packaged game resolves every contact.
    if(FParse::Param(FCommandLine::Get(),TEXT("BowCamera"))){
        const int32 F=++DuelFrame;
        int32 Take=0;
        FParse::Value(FCommandLine::Get(),TEXT("BowTier="),Take);
        auto Press=[&](FKey Button,bool Down){
            PC->InputKey(FInputKeyEventArgs(nullptr,INPUTDEVICEID_NONE,Button,Down?IE_Pressed:IE_Released,Down?1.f:0.f,false,0));
        };
        auto ClickKey=[&](FKey Button){Press(Button,true);Press(Button,false);};
        const bool Wolf=Take==0 || Take==2 || Take==4;
        const bool Exhausted=Take==3 || Take==6;
        const bool Timed=Take==1 || Take==4;
        const bool BashTake=Take==2 || Take==5;
        const bool ProfileView=Take==0 || Take==3 || Take==4 || Take==5;
        static int32 ImpactAt=0,PushAt=0,GuardAt=0;
        if(F==8)ClickKey(EKeys::Enter);
        if(F==35)ClickKey(EKeys::Seven);
        if(F==36 || (F==37 && !Wolf))ClickKey(EKeys::Y);
        if(F==40)ClickKey(EKeys::L);
        if(F==41){
            if(ProfileView){
                TourEye=GetWorld()->SpawnActor<ACameraActor>();
                if(TourEye.IsValid()){
                    TourEye->GetCameraComponent()->SetFieldOfView(54.f);
                    PC->SetViewTarget(TourEye.Get());
                }
            }else if(Take==2 || Take==7){Press(EKeys::LeftShift,true);Press(EKeys::F10,true);}
        }
        if(F==44 && (Take==2 || Take==7)){Press(EKeys::F10,false);Press(EKeys::LeftShift,false);}
        if(F==48 && DuelTarget.IsValid()){
            const auto EnemyPos=DuelTarget->GetActorLocation();
            GetCharacterMovement()->StopMovementImmediately();
            SetActorLocation(FVector(EnemyPos.X-315.,EnemyPos.Y,GetActorLocation().Z+8.),false,nullptr,ETeleportType::TeleportPhysics);
            if(Exhausted){Vitals->Vitals.Stamina=4.f;Vitals->OnVitalsUpdated.Broadcast();}
        }
        if(F>=49 && DuelTarget.IsValid()){
            auto* Foe=DuelTarget.Get();
            const auto Delta=Foe->GetActorLocation()-GetActorLocation();
            const auto Ahead=Delta.GetSafeNormal2D();
            PC->SetControlRotation(Ahead.Rotation());
            if(!GuardAt && (Timed?(Foe->Brain.Telegraph && Foe->Brain.Delay<=.155f):F>=58)){
                Press(EKeys::RightMouseButton,true);GuardAt=F;
            }
            if(BashTake && !PushAt){
                if(Delta.Size2D()>124.)AddMovementInput(Ahead,.48f);
                if(Delta.Size2D()<146. && F>=68){
                    if(Take==5)Press(EKeys::W,true);
                    PushAt=F;
                }
            }
            if(PushAt && F==PushAt+3)ClickKey(EKeys::LeftMouseButton);
            if(PushAt && F==PushAt+9){
                Press(EKeys::RightMouseButton,false);
                if(Take==5)Press(EKeys::W,false);
            }
            if(!ImpactAt && (ShieldGuard.recoil>0 || ShieldGuard.broken>0 || Foe->Prone.remaining>0 || ShieldBash.pushTime>0)){
                ImpactAt=F;
                UE_LOG(LogTemp,Display,TEXT("FilmImpact t=%d f=%d raised=%d hp=%.0f energy=%.1f broken=%.2f prone=%.2f push=%.2f parry=%.2f"),
                    Take,F,GuardAt,Vitals->Vitals.Health,Vitals->Vitals.Stamina,ShieldGuard.broken,Foe->Prone.remaining,ShieldBash.pushTime,Foe->Brain.RiposteTime);
            }
            if(ImpactAt){
                const int32 Since=F-ImpactAt;
                if(Since==16)Press(EKeys::RightMouseButton,false);
                if(Since>22 && Delta.Size2D()>137.)AddMovementInput(Ahead,.68f);
                if(Take==5 && Since==37)Press(EKeys::Down,true);
                const int32 Counter=Take==5?48:Exhausted?62:31;
                if(Since>=Counter && (Since-Counter)%40==0)ClickKey(EKeys::LeftMouseButton);
            }
            if(F%15==0)UE_LOG(LogTemp,Display,TEXT("FilmState t=%d f=%d guard=%d hp=%.0f enemy=%.0f gap=%.0f"),Take,F,int(ShieldGuard.held),Vitals->Vitals.Health,Foe->Brain.Health,Delta.Size2D());
        }
        if(TourEye.IsValid()){
            const auto Focus=GetActorLocation()+FVector(72,0,Wolf?12.:30.);
            const auto Eye=Focus+FVector(-68.+F*.38,Wolf?-494.:-565.,Wolf?34.:54.);
            TourEye->SetActorLocationAndRotation(Eye,(Focus-Eye).Rotation());
        }
        if(F>=51 && F<339 && F%3==0){
            const auto Path=FPaths::ProjectSavedDir()/FString::Printf(TEXT("Archery-%d-%04d.png"),Take,F);
            FScreenshotRequest::RequestScreenshot(Path,false,false);
        }
        if(F==355)FPlatformMisc::RequestExit(false);
        return;
    }
