    // Isolated input replay. The packaged game handles aim, arrows, damage and loot.
    if(FParse::Param(FCommandLine::Get(),TEXT("BowCamera"))){
        const int32 F=++DuelFrame;
        int32 Kind=0;
        FParse::Value(FCommandLine::Get(),TEXT("DuelForm="),Kind);
        int32 Tier=0;
        FParse::Value(FCommandLine::Get(),TEXT("BowTier="),Tier);
        const int32 Take=Tier; Tier=Take==3?9:0;
        auto Press=[&](FKey Button,bool Down){
            PC->InputKey(FInputKeyEventArgs(nullptr,INPUTDEVICEID_NONE,Button,Down?IE_Pressed:IE_Released,Down?1.f:0.f,false,0));
        };
        auto ClickKey=[&](FKey Button){Press(Button,true);Press(Button,false);};
        if(F==8) ClickKey(EKeys::Enter);
        if(F==31){
            // Free one slot in the isolated arena arsenal for the actual workshop product.
            for(int32 I=0;I<SurvivalInventory::Slots;++I){
                if(Inventory->GetSlot(I).Type==SurvivalInventory::Item::WoodenClub){Inventory->RemoveItem(I,1);break;}
            }
            DzLoot::Bag Bag;
            const int32 Region=DzHabitat::Order[Tier];
            for(int& Qty:Bag.stock[Region])Qty=8;
            auto Result=DzExpedition::make(Bag,Region,6,[this](SurvivalInventory::Item Product){
                return Inventory->AddItem(static_cast<ESurvivalItem>(Product),1)==1;
            });
            if(Result!=DzExpedition::Result::Done){FPlatformMisc::RequestExit(false);return;}
            for(int32 I=0;I<SurvivalInventory::Slots;++I)
                if(Inventory->GetSlot(I).Type==SurvivalInventory::BowAt(Tier))Inventory->EquipTo(I,11);
        }
        if(F==35) ClickKey(EKeys::Eight);
        if(F>=36 && F<36+Kind) ClickKey(EKeys::Y);
        if(F==40 && CombatWeapon()!=SurvivalInventory::BowAt(Tier)){
            UE_LOG(LogTemp,Error,TEXT("Archery equip failed"));
            FPlatformMisc::RequestExit(false);return;
        }
        if(F==45)ClickKey(EKeys::L);
        if(DuelTarget.IsValid() && !KillFrame){
            auto* Beast=DuelTarget.Get();
            const auto Centre=Beast->GetActorLocation();
            const auto From=FollowCamera->GetComponentLocation();
            const auto Across=Beast->GetActorRightVector();
            const int32 Cycle=F<155?0:F<282?1:2;
            const bool Skull=Take==3 || (Take==1 && Cycle==0) || (Take!=1 && Cycle==2);
            const bool Leg=!Skull && (Cycle==0 || (Take==1 && Cycle==1));
            const double Sign=Take==2?-1.:1.;
            const double BaseZ=Skull?(Kind==1?56.:79.):Leg?(Kind==1?-43.:-57.):12.;
            const double BaseY=Leg?Sign*21.:0.;
            static double Z,Y;
            if(F==46 || F==155 || F==282 || F%10==0 || F==133 || F==249 || F==365){
                Z=BaseZ;Y=BaseY;
                bool FoundSpot=false;
                if(Leg || Skull){
                    for(int32 H:{0,9,-9,18,-18,27,-27,36,-36}){
                        for(int32 S:{0,9,-9,17,-17}){
                            const auto Test=Centre+Across*(BaseY+S)+FVector(0,0,BaseZ+H);
                            const auto Ray=(Test-From).GetSafeNormal();
                            const auto Probe=Beast->LocateArrow(Test-Ray*52.,Ray);
                            const auto Area=Probe.Zone;
                            if(Skull?Area==DzWound::Zone::Head:(Area==DzWound::Zone::LeftLeg || Area==DzWound::Zone::RightLeg)){
                                Z=BaseZ+H;Y=BaseY+S;FoundSpot=true;break;
                            }
                        }
                        if(FoundSpot)break;
                    }
                }
            }
            const double Air=(Centre-From).Size()/(Tier==9?6200.:4400.);
            const auto Aim=Centre+Across*Y+FVector(0,0,Z+490.*Air*Air)-From;
            PC->SetControlRotation(Aim.Rotation());
            if(F>=55 && (F-55)%116==0)Press(EKeys::LeftMouseButton,true);
            if(F>=135 && (F-135)%116==0)Press(EKeys::LeftMouseButton,false);
            if(F==129 || (Take==3 && F==106)){
                if(!TourEye.IsValid())TourEye=GetWorld()->SpawnActor<ACameraActor>();
                if(TourEye.IsValid()){
                    TourEye->GetCameraComponent()->SetFieldOfView(51.f);
                    PC->SetViewTarget(TourEye.Get());
                }
            }
            if(TourEye.IsValid()){
                const auto Front=Beast->GetActorForwardVector();
                const auto FocusPoint=Centre+FVector(0,0,Take==3?78.:Take==1?70.:0.);
                const double Reach=Take==3?246.:Take==1?301.:Kind==1?436.:536.;
                const double Arc=.84+.16*FMath::Sin((F-133)*.016);
                const auto Eye=FocusPoint+(Front*FMath::Cos(Arc)+Across*(Sign*FMath::Sin(Arc)))*Reach+FVector(0,0,12.);
                TourEye->SetActorLocationAndRotation(Eye,(FocusPoint-Eye).Rotation());
            }
            if(F%30==0)UE_LOG(LogTemp,Display,TEXT("Archer check f=%d pinned=%d pace=%.2f speed=%.1f"),F,Beast->ArrowCount(),Beast->Wounds.pace(),Beast->GetVelocity().Size2D());
        }
        if(KillFrame && TourEye.IsValid()){
            const auto Eye=TourEye->GetActorLocation();
            TourEye->SetActorRotation(FMath::RInterpTo(TourEye->GetActorRotation(),(FallFocus-Eye).Rotation(),GetWorld()->GetDeltaSeconds(),3.f));
        }
        if(F>=42 && F<=520 && F%2==0){
            const auto Path=FPaths::ProjectSavedDir()/FString::Printf(TEXT("Archery-%d-%04d.png"),Take,F);
            FScreenshotRequest::RequestScreenshot(Path,false,false);
        }
        if(F==540)FPlatformMisc::RequestExit(false);
        return;
    }
